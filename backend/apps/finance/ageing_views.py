from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .ageing import ageing_report
from .views import require_finance


@login_required
def ageing(request):
    require_finance(request.user)
    return render(request, "finance/ageing.html", ageing_report())
