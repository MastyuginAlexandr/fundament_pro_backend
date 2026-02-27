from django.shortcuts import render, get_object_or_404
from django.conf import settings
from minio import Minio
from minio.error import S3Error
import os

SOIL_TYPES = [
    {
        'id': 1,
        'name': 'Глина мягкопластичная',
        'resistance': 'R = 150 кПа',
        'image_key': 'soft_clay.png',
        'description': 'Глина мягкопластичная — слабый связный грунт с высокой влажностью и низкой несущей способностью. Характеризуется значительными деформациями под нагрузкой и требует увеличенной длины или количества свай при расчёте фундамента. Данный тип грунта имеет коэффициент пористости более 0,9 и показатель текучести от 0,5 до 0,75, что делает его нестабильным основанием для строительства без дополнительного укрепления.',
        'category': 'Мягкопластичная'
    },
    {
        'id': 2,
        'name': 'Глина твёрдая',
        'resistance': 'R = 250 кПа',
        'image_key': 'hard_clay.png',
        'description': 'Глина твёрдая представляет собой плотный связный грунт с хорошими несущими свойствами. Характеризуется низкой влажностью и высокой плотностью, что обеспечивает стабильность основания. При расчёте свайного фундамента данный тип грунта позволяет использовать меньшее количество свай или уменьшить их длину по сравнению с мягкопластичными грунтами. Коэффициент пористости обычно менее 0,6, показатель текучести менее 0,25.',
        'category': 'Твёрдая'
    },
    {
        'id': 3,
        'name': 'Суглинок твёрдый',
        'resistance': 'R = 280 кПа',
        'image_key': 'hard_loam.png',
        'description': 'Суглинок твёрдый — это смешанный грунт, содержащий глинистые и песчаные частицы в соотношении примерно 30-50% глины. Обладает хорошими несущими свойствами и умеренной водопроницаемостью. Данный тип грунта широко распространён и часто используется в качестве основания для свайных фундаментов. Характеризуется стабильностью при сезонных изменениях влажности и хорошей способностью к уплотнению.',
        'category': 'Твёрдый'
    },
    {
        'id': 4,
        'name': 'Песок средней плотности',
        'resistance': 'R = 300 кПа',
        'image_key': 'medium_sand.png',
        'description': 'Песок средней плотности — несвязный грунт с хорошими дренирующими свойствами. Характеризуется коэффициентом пористости от 0,55 до 0,7. Данный тип грунта обеспечивает хорошую несущую способность и стабильность основания. При расчёте свайного фундамента песок средней плотности позволяет эффективно использовать остриё сваи для передачи нагрузки. Грунт не подвержен морозному пучению при правильном дренаже.',
        'category': 'Средней плотности'
    },
    {
        'id': 5,
        'name': 'Песок плотный',
        'resistance': 'R = 400 кПа',
        'image_key': 'dense_sand.png',
        'description': 'Песок плотный — наиболее прочный из представленных типов грунтов. Характеризуется коэффициентом пористости менее 0,55 и высокой несущей способностью. Данный тип грунта обеспечивает максимальную стабильность основания и позволяет использовать минимальное количество свай при расчёте фундамента. Песок плотный практически не подвержен осадкам и деформациям, что делает его идеальным основанием для ответственных сооружений.',
        'category': 'Плотный'
    },
]

CALCULATION_REQUEST = {
    'id': 1,
    'created_date': '15.03.2024',
    'required_load': 500,
    'services': [
        {'soil_id': 1, 'depth': 5.0},
        {'soil_id': 2, 'depth': 3.0}
    ],
    'result': {
        'total_depth': 120,
        'piles_count': 24
    }
}


def get_minio_client():
    try:
        client = Minio(
            settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_USE_HTTPS
        )
        return client
    except Exception as e:
        print(f"Ошибка подключения к MinIO: {e}")
        return None


def get_image_url(image_key):
    protocol = 'https' if settings.MINIO_USE_HTTPS else 'http'
    endpoint = getattr(settings, 'MINIO_PUBLIC_ENDPOINT', settings.MINIO_ENDPOINT)
    return f"{protocol}://{endpoint}/{settings.MINIO_BUCKET_NAME}/{image_key}"


def index_view(request):
    search_query = request.GET.get('soil_name', '').strip()
    
    filtered_soils = SOIL_TYPES
    if search_query:
        filtered_soils = [
            soil for soil in SOIL_TYPES
            if search_query.lower() in soil['name'].lower()
        ]
    
    soil_types_with_urls = []
    for soil in filtered_soils:
        soil_copy = soil.copy()
        soil_copy['image_url'] = get_image_url(soil['image_key'])
        soil_types_with_urls.append(soil_copy)
    
    cart_count = len(CALCULATION_REQUEST['services'])
    
    context = {
        'soil_types': soil_types_with_urls,
        'search_query': search_query,
        'cart_count': cart_count,
    }
    
    return render(request, 'fundament/index.html', context)


def details_view(request, soil_id):
    try:
        soil_id = int(soil_id)
    except (ValueError, TypeError):
        from django.http import Http404
        raise Http404("Услуга не найдена")
    
    soil = None
    for s in SOIL_TYPES:
        if s['id'] == soil_id:
            soil = s.copy()
            break
    
    if not soil:
        from django.http import Http404
        raise Http404("Услуга не найдена")
    
    soil['image_url'] = get_image_url(soil['image_key'])
    
    context = {
        'soil': soil,
    }
    
    return render(request, 'fundament/details.html', context)


def calculation_view(request, request_id):
    try:
        request_id = int(request_id)
    except (ValueError, TypeError):
        from django.http import Http404
        raise Http404("Заявка не найдена")
    
    calculation_request = CALCULATION_REQUEST.copy()
    
    enriched_services = []
    for service in calculation_request['services']:
        soil_id = service['soil_id']
        soil = next((s for s in SOIL_TYPES if s['id'] == soil_id), None)
        if soil:
            service_copy = service.copy()
            service_copy['name'] = soil['name']
            service_copy['resistance'] = soil['resistance']
            service_copy['image_url'] = get_image_url(soil['image_key'])
            enriched_services.append(service_copy)
    
    calculation_request['services'] = enriched_services
    
    context = {
        'request': calculation_request,
    }
    
    return render(request, 'fundament/calculation.html', context)
