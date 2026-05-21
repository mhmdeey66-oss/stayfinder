from django.shortcuts import render

def about(request):
    return render(request, 'pages/about.html')

def support(request):
    return render(request, 'pages/support.html')

def legal(request, page_type):
    # page_type will be 'terms' or 'privacy'
    template_name = f'pages/legal.html'
    return render(request, template_name, {'page_type': page_type})

def placeholder(request, page_name):
    return render(request, 'pages/placeholder.html', {'page_name': page_name})
