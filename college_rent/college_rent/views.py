from django.shortcuts import render
from colleges.models import College
from properties.models import Property

def home(request):
    colleges = College.objects.all()
    selected_college = None
    properties = Property.objects.none()

    college_id = request.GET.get('college')

    if college_id:
        selected_college = College.objects.get(id=college_id)
        properties = Property.objects.filter(
            college=selected_college
        )

    return render(request, 'index.html', {
        'colleges': colleges,
        'properties': properties,
        'selected_college': selected_college
    })
