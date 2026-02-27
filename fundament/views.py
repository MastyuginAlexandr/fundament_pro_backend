from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.db import connection
from django.conf import settings
from django.http import Http404, JsonResponse
from .models import Soil, Foundation, FoundationSoil
from .utils import get_image_url
import re
from decimal import Decimal


def index_view(request):
    search_query = request.GET.get('soil_name', '').strip()
    
    soils = Soil.objects.active()
    if search_query:
        soils = soils.filter(name__icontains=search_query)
    
    cart_count = 0
    has_draft = False
    draft_id = None
    
    if request.user.is_authenticated:
        draft_foundation = Foundation.objects.get_draft_for_user(request.user)
        if draft_foundation:
            cart_count = draft_foundation.foundation_soils.count()
            has_draft = True
            draft_id = draft_foundation.id
    
    soil_types_with_urls = []
    for soil in soils:
        soil_dict = {
            'id': soil.id,
            'name': soil.name,
            'resistance': f'R = {soil.resistance} кПа',
            'image_key': soil.image_key,
            'image_url': get_image_url(soil.image_key) if soil.image_key else '',
        }
        soil_types_with_urls.append(soil_dict)
    
    context = {
        'soil_types': soil_types_with_urls,
        'search_query': search_query,
        'cart_count': cart_count,
        'has_draft': has_draft,
        'draft_id': draft_id,
    }
    
    return render(request, 'fundament/index.html', context)


def details_view(request, soil_id):
    try:
        soil = Soil.objects.get(id=soil_id, is_deleted=False)
    except Soil.DoesNotExist:
        return redirect('fundament:index')
    
    soil_dict = {
        'id': soil.id,
        'name': soil.name,
        'resistance': f'R = {soil.resistance} кПа',
        'category': soil.category,
        'description': soil.description,
        'image_key': soil.image_key,
        'image_url': get_image_url(soil.image_key) if soil.image_key else '',
    }
    
    context = {
        'soil': soil_dict,
    }
    
    return render(request, 'fundament/details.html', context)


@login_required
def foundation_view(request, foundation_id):
    try:
        foundation = Foundation.objects.get(id=foundation_id)
    except Foundation.DoesNotExist:
        return redirect('fundament:index')
    
    if foundation.status == 'удалён':
        return redirect('fundament:index')
    
    foundation_soils = foundation.foundation_soils.select_related('soil').all()
    
    services = []
    for fs in foundation_soils:
        service_dict = {
            'foundation_soil_id': fs.id,
            'soil_id': fs.soil.id,
            'name': fs.soil.name,
            'resistance': f'R = {fs.soil.resistance} кПа',
            'depth': float(fs.depth),
            'image_url': get_image_url(fs.soil.image_key) if fs.soil.image_key else '',
        }
        services.append(service_dict)
    
    foundation_dict = {
        'id': foundation.id,
        'status': foundation.status,
        'created_date': foundation.created_at.strftime('%d.%m.%Y'),
        'required_load': float(foundation.required_load) if foundation.required_load else None,
        'services': services,
        'result': {
            'total_depth': float(foundation.total_depth) if foundation.total_depth else None,
            'piles_count': foundation.piles_count if foundation.piles_count else None,
        }
    }
    
    context = {
        'foundation': foundation_dict,
        'can_delete': foundation.status == 'черновик' and foundation.creator == request.user,
    }
    
    return render(request, 'fundament/foundation.html', context)


@login_required
def add_to_foundation_view(request):
    if request.method != 'POST':
        return redirect('fundament:index')
    
    soil_id = request.POST.get('soil_id')
    
    if not soil_id:
        return redirect('fundament:index')
    
    try:
        soil = Soil.objects.get(id=soil_id, is_deleted=False)
    except Soil.DoesNotExist:
        return redirect('fundament:index')
    
    draft_foundation = Foundation.objects.get_draft_for_user(request.user)
    
    if not draft_foundation:
        draft_foundation = Foundation.objects.create(
            creator=request.user,
            status='черновик',
            required_load=Decimal('500.00')
        )
    
    FoundationSoil.objects.get_or_create(
        foundation=draft_foundation,
        soil=soil,
        defaults={'depth': Decimal('5.0')}
    )
    
    foundation_soils = draft_foundation.foundation_soils.all()
    total_depth = sum(float(fs.depth) for fs in foundation_soils)
    draft_foundation.total_depth = Decimal(str(total_depth))
    draft_foundation.save()
    
    return redirect('fundament:foundation', foundation_id=draft_foundation.id)


@login_required
def delete_foundation_view(request, foundation_id):
    if request.method != 'POST':
        return redirect('fundament:index')
    
    foundation = get_object_or_404(Foundation, id=foundation_id, creator=request.user)
    
    if foundation.status != 'черновик':
        return redirect('fundament:foundation', foundation_id=foundation_id)
    
    with connection.cursor() as cursor:
        cursor.execute(
            "UPDATE fundament_foundation SET status = %s WHERE id = %s",
            ['удалён', foundation_id]
        )
    
    return redirect('fundament:index')
