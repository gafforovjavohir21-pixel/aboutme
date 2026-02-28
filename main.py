"""
G'afforov Javohir — Portfolio Backend
Django + REST Framework asosida qurilgan
"""

import os
from pathlib import Path
from django.db import models
from django.core.mail import send_mail
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.shortcuts import render
from rest_framework import serializers, viewsets, status
from rest_framework.decorators import api_view
from rest_framework.response import Response
import json

# ─────────────────────────────────────────
# SETTINGS
# ─────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent

if not settings.configured:
    settings.configure(
        DEBUG=True,
        SECRET_KEY='javohir-portfolio-secret-key-2024',
        ALLOWED_HOSTS=['*'],
        INSTALLED_APPS=[
            'django.contrib.contenttypes',
            'django.contrib.auth',
            'rest_framework',
            'corsheaders',
        ],
        MIDDLEWARE=[
            'corsheaders.middleware.CorsMiddleware',
            'django.middleware.common.CommonMiddleware',
        ],
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': BASE_DIR / 'portfolio.db',
            }
        },
        TEMPLATES=[{
            'BACKEND': 'django.template.backends.django.DjangoTemplates',
            'DIRS': [BASE_DIR / 'templates'],
            'APP_DIRS': True,
            'OPTIONS': {'context_processors': [
                'django.template.context_processors.request',
            ]},
        }],
        STATIC_URL='/static/',
        STATICFILES_DIRS=[BASE_DIR / 'static'],
        EMAIL_BACKEND='django.core.mail.backends.console.EmailBackend',
        DEFAULT_AUTO_FIELD='django.db.models.BigAutoField',
        CORS_ALLOW_ALL_ORIGINS=True,
        REST_FRAMEWORK={
            'DEFAULT_RENDERER_CLASSES': ['rest_framework.renderers.JSONRenderer'],
        },
    )


# ─────────────────────────────────────────
# MODELS
# ─────────────────────────────────────────

class Project(models.Model):
    """Loyiha modeli"""

    CATEGORY_CHOICES = [
        ('backend',   'Backend'),
        ('design',    'Grafik Dizayn'),
        ('fullstack', 'Full Stack'),
        ('bot',       'Telegram Bot'),
        ('ui',        'UI/UX'),
    ]

    title       = models.CharField(max_length=200, verbose_name='Nomi')
    description = models.TextField(verbose_name='Tavsif')
    category    = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    tags        = models.JSONField(default=list, verbose_name='Teglar')
    image       = models.ImageField(upload_to='projects/', blank=True, null=True)
    github_url  = models.URLField(blank=True, verbose_name='GitHub')
    live_url    = models.URLField(blank=True, verbose_name='Live Link')
    featured    = models.BooleanField(default=False, verbose_name='Asosiy')
    order       = models.PositiveIntegerField(default=0, verbose_name='Tartib')
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', '-created_at']
        verbose_name = 'Loyiha'
        verbose_name_plural = 'Loyihalar'

    def __str__(self):
        return self.title


class Skill(models.Model):
    """Ko'nikma modeli"""

    name       = models.CharField(max_length=100)
    icon       = models.CharField(max_length=10, default='⚡')
    level      = models.PositiveIntegerField(default=80, help_text='0–100')
    description= models.CharField(max_length=200, blank=True)
    order      = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f'{self.name} ({self.level}%)'


class ContactMessage(models.Model):
    """Aloqa xabarlari"""

    name       = models.CharField(max_length=100, verbose_name='Ism')
    email      = models.EmailField(verbose_name='Email')
    subject    = models.CharField(max_length=200, verbose_name='Mavzu')
    message    = models.TextField(verbose_name='Xabar')
    is_read    = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} — {self.subject}'


class Certificate(models.Model):
    """Sertifikat modeli"""

    title      = models.CharField(max_length=200)
    issuer     = models.CharField(max_length=200)
    year       = models.CharField(max_length=10)
    image      = models.ImageField(upload_to='certs/', blank=True, null=True)

    def __str__(self):
        return self.title


# ─────────────────────────────────────────
# SERIALIZERS
# ─────────────────────────────────────────

class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Project
        fields = '__all__'


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Skill
        fields = '__all__'


class ContactSerializer(serializers.ModelSerializer):
    class Meta:
        model  = ContactMessage
        fields = ['name', 'email', 'subject', 'message']


class CertificateSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Certificate
        fields = '__all__'


# ─────────────────────────────────────────
# VIEWS
# ─────────────────────────────────────────

class ProjectViewSet(viewsets.ReadOnlyModelViewSet):
    """
    GET /api/projects/          — barcha loyihalar
    GET /api/projects/{id}/     — bitta loyiha
    GET /api/projects/?category=backend — filter
    GET /api/projects/?featured=true   — asosiy loyihalar
    """
    serializer_class = ProjectSerializer

    def get_queryset(self):
        qs = Project.objects.all()
        category = self.request.query_params.get('category')
        featured = self.request.query_params.get('featured')
        if category:
            qs = qs.filter(category=category)
        if featured == 'true':
            qs = qs.filter(featured=True)
        return qs


class SkillViewSet(viewsets.ReadOnlyModelViewSet):
    """GET /api/skills/"""
    queryset         = Skill.objects.all()
    serializer_class = SkillSerializer


class CertificateViewSet(viewsets.ReadOnlyModelViewSet):
    """GET /api/certificates/"""
    queryset         = Certificate.objects.all()
    serializer_class = CertificateSerializer


@api_view(['POST'])
def contact_view(request):
    """
    POST /api/contact/
    Body: { name, email, subject, message }
    """
    serializer = ContactSerializer(data=request.data)
    if serializer.is_valid():
        msg = serializer.save()

        # Email yuborish (console backend — debug uchun)
        try:
            send_mail(
                subject=f'[Portfolio] {msg.subject}',
                message=f'Kimdan: {msg.name} <{msg.email}>\n\n{msg.message}',
                from_email='noreply@javohir.uz',
                recipient_list=['javohir@example.com'],
                fail_silently=True,
            )
        except Exception:
            pass

        return Response(
            {'status': 'ok', 'message': 'Xabar yuborildi! Tez orada bog\'lanaman 🚀'},
            status=status.HTTP_201_CREATED
        )

    return Response(
        {'status': 'error', 'errors': serializer.errors},
        status=status.HTTP_400_BAD_REQUEST
    )


@api_view(['GET'])
def portfolio_summary(request):
    """
    GET /api/summary/
    Portfolio uchun umumiy statistika
    """
    return Response({
        'projects_count':     Project.objects.count(),
        'skills_count':       Skill.objects.count(),
        'featured_projects':  Project.objects.filter(featured=True).count(),
        'categories':         list(Project.objects.values_list('category', flat=True).distinct()),
        'messages_count':     ContactMessage.objects.count(),
        'unread_messages':    ContactMessage.objects.filter(is_read=False).count(),
    })


# ─────────────────────────────────────────
# URL PATTERNS
# ─────────────────────────────────────────

from django.urls import path, include
from rest_framework.routers import DefaultRouter

router = DefaultRouter()
router.register('projects',     ProjectViewSet,     basename='project')
router.register('skills',       SkillViewSet,       basename='skill')
router.register('certificates', CertificateViewSet, basename='certificate')

urlpatterns = [
    path('api/', include(router.urls)),
    path('api/contact/', contact_view,       name='contact'),
    path('api/summary/', portfolio_summary,  name='summary'),
]


# ─────────────────────────────────────────
# SEED DATA — test uchun
# ─────────────────────────────────────────

def seed_data():
    """
    python main.py seed
    Bazani namuna ma'lumotlar bilan to'ldirish
    """
    projects = [
        dict(title='E-Commerce Platform', category='backend', featured=True, order=1,
             description='Django REST asosida to\'liq onlayn do\'kon.',
             tags=['Python','Django','PostgreSQL','REST API'], github_url='https://github.com/javohir'),
        dict(title='Brend Identifikatsiya', category='design', featured=False, order=2,
             description='IT kompaniya uchun to\'liq brend paket.',
             tags=['Logo','Brending','Illustrator']),
        dict(title='Task Management App', category='fullstack', featured=True, order=3,
             description='Real-time vazifalar boshqaruv tizimi.',
             tags=['Django','WebSocket','Docker']),
        dict(title='Telegram Bot', category='bot', featured=False, order=4,
             description='Biznes uchun avtomatlashtirilgan bot.',
             tags=['Python','Telegram API','Django']),
        dict(title='Analytics Dashboard', category='ui', featured=True, order=5,
             description='Monitoring uchun zamonaviy dashboard.',
             tags=['HTML','CSS','JavaScript','Chart.js']),
        dict(title='Social Media Kit', category='design', featured=False, order=6,
             description='Brend uchun to\'liq social media to\'plami.',
             tags=['Illustrator','Photoshop','Figma']),
    ]

    skills = [
        dict(name='Python',    icon='🐍', level=90, order=1),
        dict(name='Django',    icon='🌐', level=85, order=2),
        dict(name='Grafik Dizayn', icon='🎨', level=88, order=3),
        dict(name='PostgreSQL',icon='🗄️', level=80, order=4),
        dict(name='Docker',    icon='🐳', level=70, order=5),
        dict(name='HTML/CSS/JS',icon='⚡', level=82, order=6),
    ]

    for p in projects:
        Project.objects.get_or_create(title=p['title'], defaults=p)
    for s in skills:
        Skill.objects.get_or_create(name=s['name'], defaults=s)

    print('✅ Seed data yaratildi!')
    print(f'   Loyihalar: {Project.objects.count()}')
    print(f'   Ko\'nikmalar: {Skill.objects.count()}')


# ─────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────

if __name__ == '__main__':
    import sys
    import django
    django.setup()

    command = sys.argv[1] if len(sys.argv) > 1 else 'runserver'

    if command == 'migrate':
        from django.core.management import call_command
        call_command('migrate')

    elif command == 'seed':
        from django.core.management import call_command
        call_command('migrate', verbosity=0)
        seed_data()

    elif command == 'runserver':
        from django.core.management import execute_from_command_line
        port = sys.argv[2] if len(sys.argv) > 2 else '8000'
        print(f'''
╔══════════════════════════════════════╗
║   G'afforov Javohir — Portfolio API  ║
║   http://localhost:{port}/api/          ║
╠══════════════════════════════════════╣
║  GET  /api/projects/                 ║
║  GET  /api/projects/?category=bot    ║
║  GET  /api/skills/                   ║
║  GET  /api/certificates/             ║
║  POST /api/contact/                  ║
║  GET  /api/summary/                  ║
╚══════════════════════════════════════╝
        ''')
        execute_from_command_line(['manage.py', 'runserver', f'0.0.0.0:{port}'])

    else:
        print(f'Noma\'lum buyruq: {command}')
        print('Foydalanish:')
        print('  python main.py migrate    — bazani yaratish')
        print('  python main.py seed       — namuna ma\'lumotlar')
        print('  python main.py runserver  — serverni ishga tushirish')
        print('  python main.py runserver 8080  — port belgilash')