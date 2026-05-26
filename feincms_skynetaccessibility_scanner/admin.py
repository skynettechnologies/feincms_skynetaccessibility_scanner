import os

from django.contrib import admin
from django.template.response import TemplateResponse
from django.shortcuts import redirect
from django.urls import path, reverse

from .models import FeinCMSSkynetScannerSettings

# Absolute path to this package's templates directory.
# Guarantees Django can find admin_dashboard.html regardless of whether
# APP_DIRS is True or the project uses a custom DIRS list.
_TEMPLATES_DIR = os.path.join(os.path.dirname(__file__), 'templates')


@admin.register(FeinCMSSkynetScannerSettings)
class SkynetScannerAdmin(admin.ModelAdmin):
    """
    Django Admin panel for FeinCMS SkynetAccessibility Scanner.

    FeinCMS sites use Django's standard admin, so this admin class integrates
    seamlessly. It behaves as a singleton (redirects changelist to the single
    object's change page) and renders the full scanner dashboard UI inside the
    admin change view.

    All Skynet API calls are made directly from browser JS -- no proxying needed.
    """

    fields = ('website_domain',)

    class Media:
        css = {'all': ('feincms_skynetaccessibility_scanner/admin/css/skynet_admin.css',)}
        js  = ('feincms_skynetaccessibility_scanner/admin/js/skynet_admin.js',)

    # ── Singleton behaviour ────────────────────────────────────────────────────

    def has_add_permission(self, request):
        return not FeinCMSSkynetScannerSettings.objects.exists()

    def changelist_view(self, request, extra_context=None):
        obj = FeinCMSSkynetScannerSettings.objects.first()
        if obj:
            return redirect(
                reverse(
                    'admin:feincms_skynetaccessibility_scanner_feincmsskynetscannersettings_change',
                    args=(obj.pk,)
                )
            )
        return super().changelist_view(request, extra_context)

    # ── Custom URL: domain-save endpoint ──────────────────────────────────────

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                '<path:object_id>/save-domain/',
                self.admin_site.admin_view(self.save_domain_view),
                name='feincms_skynet_save_domain',
            ),
        ]
        return custom + urls

    def save_domain_view(self, request, object_id):
        """Handle domain save form POST from the dashboard admin view."""
        if request.method == 'POST':
            obj = FeinCMSSkynetScannerSettings.objects.filter(pk=object_id).first()
            if obj:
                domain = request.POST.get('website_domain', '').strip()
                obj.website_domain = domain
                obj.save()

        return redirect(
            reverse(
                'admin:feincms_skynetaccessibility_scanner_feincmsskynetscannersettings_change',
                args=(object_id,)
            )
        )

    # ── Override change_view to render the scanner dashboard ──────────────────

    def change_view(self, request, object_id, form_url='', extra_context=None):
        obj = self.get_object(request, object_id)
        if obj is None:
            return self._get_obj_does_not_exist_redirect(request, self.model._meta, object_id)

        # ── Pull real admin user data to pre-fill registration ────────────
        admin_user   = request.user
        admin_name   = (
            admin_user.get_full_name()
            or admin_user.get_username()
            or ''
        )
        admin_email   = admin_user.email or ''
        admin_company = (
            getattr(admin_user, 'company', None)
            or obj.website_domain
            or ''
        )

        context = {
            **self.admin_site.each_context(request),
            'title':                 'SkynetAccessibility Scanner',
            'opts':                  self.model._meta,
            'app_label':             self.model._meta.app_label,
            'original':              obj,
            'has_change_permission': self.has_change_permission(request, obj),
            'settings':              obj,
            'website_id':            obj.website_id,
            'domain':                obj.website_domain,
            'save_domain_url':       reverse('admin:feincms_skynet_save_domain', args=(object_id,)),
            # ── Admin user fields for JS registration ──────────────────
            'admin_name':            admin_name,
            'admin_email':           admin_email,
            'admin_company':         admin_company,
            **(extra_context or {}),
        }

        # Use TemplateResponse (the proper Django admin way) with explicit
        # template dirs fallback so the template is found even when APP_DIRS
        # is False or the installed package path is not on the loader's search path.
        template_name = 'feincms_skynetaccessibility_scanner/admin_dashboard.html'
        try:
            return TemplateResponse(request, template_name, context)
        except Exception:
            # Absolute-path fallback: build a bare Engine pointing directly at
            # this package's templates/ folder and render from there.
            from django.template import Engine
            from django.http import HttpResponse
            engine = Engine(
                dirs=[_TEMPLATES_DIR],
                loaders=['django.template.loaders.filesystem.Loader'],
                builtins=[
                    'django.templatetags.static',
                    'django.templatetags.i18n',
                ],
            )
            template = engine.get_template(template_name)
            content = template.render(context, request)
            return HttpResponse(content)

    def save_model(self, request, obj, form, change):
        obj.save()