"""Human Resources (HR) accounts: every city's records, like an admin, but view only.

An HR user is a plain employee in the database plus an HRAccount row. For each
request this middleware lets them see what an admin sees (is_superuser is set
on the in-memory user only, never saved) and refuses every page or action that
is not on the allow list below. Anything new is therefore blocked for HR until
it is added here on purpose.
"""
from django.conf import settings
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme

from authentication.models import HRAccount

BLOCKED_MESSAGE = 'HR accounts can view records only. Nothing was changed.'

# Pages and downloads that only read, by full view name (namespace included, so the
# admin site's own 'index' and 'login' never match). None of these views writes to the database.
VIEW_PAGES = frozenset({
    'index', 'universal_records', 'logout_page', 'login', 'frontend:verify_data', 'equipment_type_options',

    'manage_certificates', 'pending_certificates', 'paid_certificates', 'unpaid_certificates',
    'report_certificates', 'report_paid_certificates', 'holded_certificates', 'cancelled_certificates',
    'rejected_certificates', 'export_certificates_csv', 'export_certificate_and_city_excel',
    'generate_certificate_pdf',

    'manage_cards', 'pending_cards', 'paid_cards', 'unpaid_cards',
    'report_cards', 'report_paid_cards', 'holded_cards', 'cancelled_cards',
    'rejected_cards', 'export_cards_csv', 'export_card_and_city_excel', 'generate_card_pdf',

    'manage_training', 'pending_training', 'paid_training', 'unpaid_training',
    'report_training', 'report_paid_training', 'holded_training', 'cancelled_training',
    'rejected_training', 'export_training_csv', 'export_training_and_city_excel',

    'manage_ndt', 'pending_ndt', 'paid_ndt', 'unpaid_ndt', 'report_ndt', 'report_paid_ndt',
    'rejected_ndt', 'export_ndt_and_city_excel',

    'manage_calibration', 'pending_calibration', 'paid_calibration', 'unpaid_calibration',
    'report_calibration', 'report_paid_calibration', 'rejected_calibration',
    'export_calibration_and_city_excel',
})
# Forms that are posted but change no records.
POST_ALLOWED = frozenset({'login', 'logout_page', 'frontend:verify_data'})


def is_hr(user):
    return bool(getattr(user, 'is_hr', False))


def _grant_view_all(user):
    user.is_hr = True
    user.is_superuser = True  # this request only
    real_save = user.save

    def save(*args, **kwargs):
        # Should anything save this user, store the real value, never admin.
        user.is_superuser = False
        try:
            return real_save(*args, **kwargs)
        finally:
            user.is_superuser = True

    user.save = save


def _wants_json(request):
    return (request.headers.get('x-requested-with') == 'XMLHttpRequest'
            or 'application/json' in request.headers.get('accept', '')
            or 'application/json' in request.headers.get('content-type', ''))


def _refuse(request):
    if _wants_json(request):
        return JsonResponse({'status': 'error', 'message': BLOCKED_MESSAGE}, status=403)
    messages.error(request, BLOCKED_MESSAGE)
    back = request.headers.get('referer')
    if (request.method == 'POST' and back
            and url_has_allowed_host_and_scheme(back, {request.get_host()}, require_https=request.is_secure())):
        return redirect(back)
    return redirect('index')


class HRViewOnlyMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        if (user.is_authenticated and not user.is_superuser
                and HRAccount.objects.filter(user_id=user.pk).exists()):
            _grant_view_all(user)
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        if not is_hr(request.user):
            return None
        if request.path.startswith((settings.STATIC_URL, settings.MEDIA_URL)):
            return None
        name = request.resolver_match.view_name if request.resolver_match else None
        if request.method in ('GET', 'HEAD') and name in VIEW_PAGES:
            return None
        if request.method == 'POST' and name in POST_ALLOWED:
            return None
        return _refuse(request)
