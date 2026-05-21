from django.shortcuts import render, redirect
from .models import College


def college_list(request):
    colleges = College.objects.all()

    # When user selects a college from dropdown
    if request.method == 'POST':
        college_id = request.POST.get('college')
        if college_id:
            return redirect('property_list', college_id=college_id)

    return render(request, 'colleges/college_list.html', {
        'colleges': colleges
    })
