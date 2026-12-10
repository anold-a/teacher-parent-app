# views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required,user_passes_test
from django.urls import reverse
from .models import Message, ProgressUpdate, Meeting
from .forms import MessageForm, ProgressUpdateForm, MeetingForm,AdminUserCreationForm
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.auth import get_user_model
from datetime import datetime
import os
from django.db.models import Q, Count
from django.http import Http404, FileResponse
from django.views.decorators.http import require_POST


import hmac
import time
from functools import wraps
from django.conf import settings
from django.core.cache import cache

GATE_SESSION_KEY = 'admin_phrase_ok_at'
GATE_TTL = 30 * 60        
MAX_ATTEMPTS = 5
LOCKOUT = 15 * 60         


def phrase_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        ok_at = request.session.get(GATE_SESSION_KEY)
        if not ok_at or time.time() - ok_at > GATE_TTL:
            request.session.pop(GATE_SESSION_KEY, None)
            return redirect('admin_gate')
        return view(request, *args, **kwargs)
    return wrapper


def admin_gate(request):
    ip = request.META.get('REMOTE_ADDR', 'unknown')
    key = f'phrase_attempts:{ip}'
    attempts = cache.get(key, 0)
    error = None

    if request.method == 'POST':
        if attempts >= MAX_ATTEMPTS:
            error = 'Too many attempts. Try again in 15 minutes.'
        else:
            entered = request.POST.get('phrase', '')
            expected = settings.ADMIN_SIGNUP_PHRASE
            if expected and hmac.compare_digest(entered.encode(), expected.encode()):
                cache.delete(key)
                request.session[GATE_SESSION_KEY] = time.time()
                return redirect('register_user')
            cache.set(key, attempts + 1, LOCKOUT)
            error = 'Incorrect phrase.'

    return render(request, 'mysiteapp/admin_gate.html', {'error': error})



def get_greeting():
    current_time = datetime.now().hour
    if current_time < 12:
        return "Good morning"
    elif 12 <= current_time < 18:
        return "Good Afternoon"
    else:
        return "Good Evening"


def is_staff_user(user):
    return user.is_staff

def is_parent(user):
    return user.role =='parent'

@phrase_required
def register_user(request):
    if request.method == 'POST':
        form = AdminUserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Account created.')
            return redirect('register_user')  
    else:
        form = AdminUserCreationForm()
    
    return render(request, 'mysiteapp/register_user.html', {'form': form})

def base(request):
    hero = {
        
        'headline_start': 'Stay close to your',
        'headline_highlight': "child's learning",
        'headline_end': ', every step of the way.',
        'subtext': 'Message teachers, follow progress updates and book meetings, all from one simple dashboard.',
        'secondary_cta': {'label': 'See how it works', 'url_name': 'register_user'},
        'points': ['Direct messages', 'Progress updates', 'Meeting scheduling'],
        'stats': [
            {'value': '500+', 'label': 'parents'},
            {'value': '40+', 'label': 'teachers'},
            {'value': '24/7', 'label': 'messaging'},
        ],
    }

      
      
      
    context = {'hero': hero, **get_landing_sections(), **get_audience_section(), **get_how_it_works_section(), **get_faq_section(), **get_contact_section(), **get_cta_section()}

    
    if request.user.is_authenticated:
        context['greeting'] = get_greeting()
        context['user_name'] = request.user.username

    return render(request, 'mysiteapp/home.html', context)


def get_landing_sections():
    return {
        'features_header': {
    'label': 'Features',
    'title': 'Everything parents and teachers need, in one place',
'subtext': 'Stay informed, stay connected and never miss what matters at school.',
},
        
      'feature_split': {
   
    'badge': 'Direct 1:1',
    'image': '/images/direct-communication.png',
    'title': 'Talk to teachers without the phone tag.',
    'subtitle': 'Want to stay close to your child’s learning?',
    'text': 'Message teachers or parents directly, any time. Every conversation stays in one place, so nothing gets lost in notebooks or missed calls.',
    'link': {'label': 'See all features', 'href': '#features'},
    'button': {'label': 'Open messages', 'href': reverse('messages')},
},
'feature_cards': [
    {'badge': 'Term by term', 'image': 'images/progress.png',
     'title': 'Progress Updates',
     'text': 'See how each student is doing in every subject, term by term, and follow improvement over time.',
     'button': 'View progress', 'href': reverse('progress_updates')},
    { 'badge': 'Easy booking', 'image': 'images/meeting.png',
     'title': 'Meetings',
     'text': 'Book and manage parent-teacher meetings in a few taps, with no back-and-forth to find a time.',
     'button': 'Book a meeting', 'href': reverse('meetings')},
    { 'badge': 'From the school', 'image': '/images/announcement.png',
     'title': 'School Announcements',
     'text': 'Get news, events and reminders in one feed, so every parent hears the same thing at the same time.',
     'button': 'Learn more', 'href': '#about'},
],
      
    }

def get_audience_section():
    return {
        'audience': {
            'label': 'Who it’s for',
            'title': 'Built for everyone around the child',
            'subtext': 'Each role gets exactly what it needs, in one place.',
            'roles': [
                {
                    'icon': 'parents',
                    'title': 'Parents',
                    'promise': 'Follow your child’s progress and talk to teachers without the phone tag.',
                    'benefits': ['Message teachers directly', 'See progress term by term', 'Book meetings in a few taps'],
                    'link': {'label': 'Log in as a parent', 'href': reverse('login')},
                },
                {
                    'icon': 'teachers',
                    'title': 'Teachers',
                    'promise': 'Post updates and schedule meetings in one place.',
                    'benefits': ['Share progress updates with parents', 'Schedule parent-teacher meetings', 'Reply to messages from one inbox'],
                    'link': {'label': 'Log in as a teacher', 'href': reverse('login')},
                },
                {
                    'icon': 'admin',
                    'title': 'School admin',
                    'promise': 'Manage accounts and keep everyone connected.',
                    'benefits': ['Create accounts for teachers and parents', 'Keep communication in one place', 'Share announcements with the whole school'],
                    'link': {'label': 'Contact us', 'href': '#contact'},
                },
            ],

        }
    }


def get_how_it_works_section():
    return {
        'how': {
            'title': 'How Elimu Hub works',
            'intro': 'From the first login to the first meeting booked, parents and teachers are connected in a few simple steps. The school sets everything up, so you only need your phone.',
            'image': 'images/works.png',
            'image_alt': 'Parents and teachers reading messages on their phones at a school',
            'subheading': 'Here’s what that looks like:',
            'steps': [
                {
                    'title': 'The school creates your account',
                    'text': 'Your school’s admin sets up your account and gives you a username and password. There is nothing to sign up for.',
                },
                {
                    'title': 'Log in and find your child’s teachers',
                    'text': 'Log in on any phone or computer. Your child’s teachers and your messages are ready as soon as you arrive.',
                },
                {
                    'title': 'Message, check progress and book meetings',
                    'text': 'Talk to teachers directly, see progress term by term and book parent-teacher meetings in a few taps.',
                },
            ],
        }
    }

def get_faq_section():
    return {
        'faq': {
            'title': 'Questions parents ask',
            'subheading': 'Quick answers about using Elimu Hub',
            'items': [
                {
                    'question': 'How do I get an account if I can’t find a sign-up button on the website?',
                    'answer': 'Your school’s admin creates your account and gives you a username and password. There is nothing to sign up for.',
                },
                {
                    'question': 'Does Elimu Hub work on my phone, or do I need to install an app first?',
                    'answer': 'Yes. Elimu Hub works in the browser on any phone, tablet or computer, with no app to install.',
                },
                {
                    'question': 'Who is able to see the messages I send to my child’s teachers?',
                    'answer': 'Only people with an account created by the school can log in, and messages are shown only to the people they are sent to and from.',
                },
                {
                    'question': 'Can I talk to my child’s teachers directly, or do I have to go through the school office?',
                    'answer': 'Yes. Send a message to any teacher from your inbox and they reply in the same place.',
                },
                {
                    'question': 'What should I do if I forget my password or can’t log in to my account?',
                    'answer': 'Ask your school’s admin to reset it for you.',
                },
            ],
            'image': 'images/screen.png',
            'image_alt': 'A parent and a teacher smiling together at a school',
            'cta_title': 'Still have questions?',
            'cta': {'label': 'Contact us', 'href': '#contact'},
       'cta': {'label': 'Contact us', 'href': '#contact'},
        },
    }



def get_contact_section():
    return {
        'contact': {
            'label': 'Contact',
            'title': 'Get in touch',
            'subtext': 'Reach out to the school office for support, admissions, or general inquiries.',
            'items': [
                {'icon': 'email', 'title': 'Email', 'text': 'office@elimuhub.ac.ke'},
                {'icon': 'phone', 'title': 'Phone', 'text': '+254 712 345 678'},
                {'icon': 'location', 'title': 'Location', 'text': 'Ngong Road, Nairobi, Kenya'},
            ],
        }
    }


def get_cta_section():
    return {
        'cta_band': {
            'title': 'Ready to stay connected?',
            'text': 'Log in to message teachers, follow progress and book meetings.',
            'button': {'label': 'Log in', 'href': reverse('login')},
        }
    }

ALLOWED_EXTENSIONS = {'.pdf', '.png', '.jpg', '.jpeg', '.docx'}
MAX_UPLOAD = 5 * 1024 * 1024

def can_message(user):
    return user.is_superuser or user.is_staff or getattr(user, 'role', None) in ('parent', 'teacher')
def get_contacts(user):
    """Who this user is allowed to message."""
    User = get_user_model()
    people = User.objects.exclude(id=user.id)
    role = getattr(user, 'role', None)
    if user.is_superuser:
        return people
    if role == 'parent':
        return people.filter(role='teacher')
    if role == 'teacher':
        return people.filter(role='parent')
    return people.none()


@login_required
@user_passes_test(can_message)
def messages_view(request, user_id=None):
    User = get_user_model()
    me = request.user
    contacts = get_contacts(me)

    if request.method == 'POST':
        content = request.POST.get('content', '').strip()
        upload = request.FILES.get('attachment')
        receiver = get_object_or_404(contacts, id=request.POST.get('receiver'))
        back = redirect('messages_with', user_id=receiver.id)

        if upload:
            ext = os.path.splitext(upload.name)[1].lower()
            if ext not in ALLOWED_EXTENSIONS:
                messages.error(request, 'That file type is not allowed. Use PDF, PNG, JPG or DOCX.')
                return back
            if upload.size > MAX_UPLOAD:
                messages.error(request, 'That file is larger than 5 MB.')
                return back

        if content or upload:
            Message.objects.create(sender=me, receiver=receiver,
                                   content=content, attachment=upload or '')
        return back

    
    conversations, seen = [], set()
    for m in (Message.objects.filter(Q(sender=me) | Q(receiver=me))
              .select_related('sender', 'receiver').order_by('-timestamp')):
        other = m.receiver if m.sender_id == me.id else m.sender
        if other.id not in seen:
            seen.add(other.id)
            conversations.append({'user': other, 'last': m})

    compose_new = bool(request.GET.get('new'))
    active = None
    if user_id is not None:
        active = get_object_or_404(User, id=user_id)
        if active.id not in seen and not contacts.filter(id=active.id).exists():
            raise Http404
    elif conversations and not compose_new:
        active = conversations[0]['user']

    thread = []
    if active:
        
        Message.objects.filter(sender=active, receiver=me, is_read=False).update(is_read=True)
        thread = list(Message.objects
                      .filter(Q(sender=me, receiver=active) | Q(sender=active, receiver=me))
                      .select_related('sender').order_by('timestamp'))

    unread = dict(Message.objects.filter(receiver=me, is_read=False)
                  .order_by().values_list('sender').annotate(n=Count('id')))
    for c in conversations:
        c['unread'] = unread.get(c['user'].id, 0)

    return render(request, 'mysiteapp/messages.html', {
        'conversations': conversations,
        'active': active,
        'thread': thread,
        'shared_files': [m for m in thread if m.attachment],
        'contacts': contacts,
        'compose_new': compose_new,
        'total_unread': sum(unread.values()),
        'progress_count': ProgressUpdate.objects.count(),
        'meeting_count': Meeting.objects.count(),
    })


@login_required
@require_POST
def mark_all_read(request):
    Message.objects.filter(receiver=request.user, is_read=False).update(is_read=True)
    return redirect('messages')


@login_required
def attachment_view(request, pk):
    m = get_object_or_404(Message, pk=pk)
    if request.user.id not in (m.sender_id, m.receiver_id) or not m.attachment:
        raise Http404
    return FileResponse(m.attachment.open('rb'), as_attachment=True, filename=m.filename)


@login_required
def progress_updates_view(request):
    if request.method == 'POST':
        form = ProgressUpdateForm(request.POST)
        if form.is_valid():
            update = form.save(commit=False)
            update.teacher = request.user
            update.save()
            return redirect('progress_updates')
        else:
            messages.info(request,'Please register before logging in to usse the application')
    updates = ProgressUpdate.objects.all()
    form = ProgressUpdateForm()
    return render(request, 'mysiteapp/progress_updates.html', {'updates': updates, 'form': form})


@login_required
def meetings_view(request):
    if request.method == 'POST':
        form = MeetingForm(request.POST)
        if form.is_valid():
            meeting = form.save(commit=False)
            meeting.teacher = request.user
            meeting.save()
            return redirect('meetings')
        else:
            messages.info(request,'Please register before logging in to use the application')
    meetings = Meeting.objects.all()
    form = MeetingForm()
    return render(request, 'mysiteapp/meetings.html', {'meetings': meetings, 'form': form})


def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('messages')  
        else:
            messages.info(request,'Please register before logging in to usse the application')
            return render(request, 'mysiteapp/login.html', {'error': 'Invalid credentials'})
    return render(request, 'mysiteapp/login.html')


def logout_view(request):
    logout(request)
    return redirect('login')