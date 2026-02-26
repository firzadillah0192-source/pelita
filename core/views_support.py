from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from .models import ChatFlowStep, SupportTicket, SupportMessage
import json

@login_required
@require_http_methods(["GET"])
def get_chat_step(request, step_id=None):
    if step_id:
        try:
            step = ChatFlowStep.objects.get(id=step_id)
        except ChatFlowStep.DoesNotExist:
            return JsonResponse({'error': 'Step not found'}, status=404)
    else:
        step = ChatFlowStep.objects.filter(is_start=True).first()
        if not step:
            # Fallback to first available node if admin forgot to check 'Is Start'
            step = ChatFlowStep.objects.first()
            
        if not step:
            # Complete fallback if unconfigured
            return JsonResponse({
                'id': 0,
                'bot_message': 'Halo! Selamat datang di Pusat Bantuan. Sepertinya admin belum mengatur panduan chat ini.',
                'is_form': True,
                'options': []
            })
    
    options = []
    for opt in step.options.all():
        options.append({
            'label': opt.label,
            'next_step_id': opt.next_step_id
        })
        
    has_tickets = False
    if getattr(step, 'is_start', False):
        has_tickets = SupportTicket.objects.filter(user=request.user).exists()
        
    return JsonResponse({
        'id': step.id,
        'bot_message': step.bot_message,
        'is_form': step.is_form,
        'is_start': getattr(step, 'is_start', False),
        'has_tickets': has_tickets,
        'form_fields': step.form_fields or [],
        'options': options
    })

@login_required
@require_http_methods(["POST"])
def submit_ticket(request):
    try:
        if request.content_type.startswith('multipart/form-data'):
            email = request.POST.get('email', request.user.email)
            phone = request.POST.get('phone', '')
            issue = request.POST.get('issue', '')
            attachment = request.FILES.get('attachment')
        else:
            data = json.loads(request.body)
            email = data.get('email', request.user.email)
            phone = data.get('phone', '')
            issue = data.get('issue', '')
            attachment = None
            
        if not issue:
            return JsonResponse({'error': 'Issue description is required'}, status=400)
            
        ticket = SupportTicket.objects.create(
            user=request.user,
            email=email,
            phone=phone,
            issue=issue
        )
        
        SupportMessage.objects.create(
            ticket=ticket,
            sender=request.user,
            message=issue,
            attachment=attachment
        )
        
        return JsonResponse({'status': 'success', 'ticket_id': ticket.id})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
@require_http_methods(["GET"])
def get_user_tickets(request):
    tickets_qs = SupportTicket.objects.filter(user=request.user).order_by('-created_at')[:5]
    tickets = []
    for t in tickets_qs:
        tickets.append({
            'id': t.id,
            'issue': t.issue[:50] + '...' if len(t.issue) > 50 else t.issue,
            'status': t.status,
            'created_at': t.created_at.strftime('%Y-%m-%d %H:%M')
        })
    return JsonResponse({'tickets': tickets})

@login_required
@require_http_methods(["GET", "POST"])
def manage_ticket_chat(request, ticket_id):
    try:
        ticket = SupportTicket.objects.get(id=ticket_id, user=request.user)
    except SupportTicket.DoesNotExist:
        return JsonResponse({'error': 'Ticket not found'}, status=404)
        
    if request.method == "POST":
        if request.content_type.startswith('multipart/form-data'):
            message = request.POST.get('message', '').strip()
            attachment = request.FILES.get('attachment')
        else:
            data = json.loads(request.body)
            message = data.get('message', '').strip()
            attachment = None
            
        if not message and not attachment:
            return JsonResponse({'error': 'Message required'}, status=400)
            
        SupportMessage.objects.create(
            ticket=ticket,
            sender=request.user,
            message=message,
            attachment=attachment
        )
        if ticket.status == 'replied':
            ticket.status = 'open'
            ticket.save()
            
        return JsonResponse({'status': 'success'})
        
    messages_qs = ticket.messages.all().order_by('created_at')
    chat_history = []
    for m in messages_qs:
        chat_history.append({
            'sender': 'user' if m.sender == request.user else 'admin',
            'sender_name': m.sender.username,
            'message': m.message,
            'attachment_url': m.attachment.url if m.attachment else None,
            'created_at': m.created_at.strftime('%Y-%m-%d %H:%M')
        })
        
    return JsonResponse({'ticket_id': ticket.id, 'status': ticket.status, 'messages': chat_history})
