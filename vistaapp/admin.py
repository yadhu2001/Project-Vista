from django.contrib import admin, messages
from django.http import HttpResponse
from django.urls import path, reverse
from django.template.response import TemplateResponse
from django.shortcuts import redirect
from django.utils.html import format_html

from import_export.admin import ImportExportModelAdmin
from import_export import resources, results

from .models import District, School, Student
import pandas as pd


# -------------------------
# Dummy resource (only to show Import button)
# -------------------------
class DummyImportResource(resources.ModelResource):
    class Meta:
        fields = ()
        import_id_fields = ()

    def import_data(self, dataset, dry_run=False, **kwargs):
        return results.Result()


# -------------------------
# Shared bulk upload + template download (District + School)
# -------------------------
class DistrictSchoolBulkUploadMixin:
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "download-template/",
                self.admin_site.admin_view(self.download_template),
                name=f"{self.model._meta.app_label}_{self.model._meta.model_name}_download_template",
            ),
        ]
        return custom_urls + urls

    def download_template(self, request):
        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = (
            'attachment; filename="district_institutions_bulk_upload_template.xlsx"'
        )

        with pd.ExcelWriter(response, engine="openpyxl") as writer:
            pd.DataFrame({"name": ["Wayanad", "Kozhikode"]}).to_excel(
                writer, sheet_name="Districts", index=False
            )

            pd.DataFrame(
                {
                    "school_code": ["SCH0001", "SCH0002"],
                    "name": ["GHSS Kalpetta", "Govt Arts College"],
                    "district": ["Wayanad", "Wayanad"],
                }
            ).to_excel(writer, sheet_name="Institutions", index=False)

        return response

    def import_action(self, request, *args, **kwargs):
        if request.method == "POST" and request.FILES.get("import_file"):
            import_file = request.FILES["import_file"]
            xls = pd.ExcelFile(import_file)

            created_districts = 0
            created_schools = 0

            if "Districts" in xls.sheet_names:
                df_districts = pd.read_excel(xls, "Districts")
                for _, row in df_districts.iterrows():
                    name = row.get("name")
                    if pd.notna(name):
                        _, created = District.objects.get_or_create(name=str(name).strip())
                        if created:
                            created_districts += 1

            if "Institutions" in xls.sheet_names:
                df_inst = pd.read_excel(xls, "Institutions")
                for _, row in df_inst.iterrows():
                    school_code = row.get("school_code")
                    school_name = row.get("name")
                    district_name = row.get("district")

                    if pd.notna(school_name) and pd.notna(district_name):
                        district, _ = District.objects.get_or_create(
                            name=str(district_name).strip()
                        )

                        # school_code optional
                        code = str(school_code).strip() if pd.notna(school_code) else ""

                        if code:
                            obj, created = School.objects.get_or_create(
                                school_code=code,
                                defaults={"name": str(school_name).strip(), "district": district},
                            )
                            if not created:
                                # update name/district if needed
                                obj.name = str(school_name).strip()
                                obj.district = district
                                obj.save(update_fields=["name", "district"])
                        else:
                            # if no code, match by (name + district)
                            _, created = School.objects.get_or_create(
                                name=str(school_name).strip(),
                                district=district,
                            )

                        if created:
                            created_schools += 1

            self.message_user(
                request,
                f"Import complete ✅ Districts added: {created_districts}, Institutions added: {created_schools}",
                level=messages.SUCCESS,
            )
            return redirect("..")

        response = super().import_action(request, *args, **kwargs)

        if isinstance(response, TemplateResponse):
            url = reverse(
                f"admin:{self.model._meta.app_label}_{self.model._meta.model_name}_download_template"
            )
            response.context_data["template_download_url"] = url

        return response


# ==========================
# DISTRICT ADMIN
# ==========================
@admin.register(District)
class DistrictAdmin(DistrictSchoolBulkUploadMixin, ImportExportModelAdmin):
    resource_class = DummyImportResource
    list_display = ("name",)
    search_fields = ("name",)


# ==========================
# SCHOOL ADMIN
# ==========================
@admin.register(School)
class SchoolAdmin(DistrictSchoolBulkUploadMixin, ImportExportModelAdmin):
    resource_class = DummyImportResource
    list_display = ("school_code", "name", "district")
    search_fields = ("school_code", "name")
    list_filter = ("district",)


# ==========================
# STUDENT EXPORTS (ACTIONS)
# ==========================
def export_selected_students(modeladmin, request, queryset):
    df = pd.DataFrame(
        list(
            queryset.values(
                "name",
                "primary_number",
                "secondary_number",
                "district__name",
                "school__name",
                "school__school_code",
            )
        )
    )
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = "attachment; filename=selected_students.xlsx"
    df.to_excel(response, index=False)
    return response


export_selected_students.short_description = "Download Selected Students (Excel)"


def download_student_bulk_template(modeladmin, request, queryset):
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="student_bulk_upload_template.xlsx"'

    with pd.ExcelWriter(response, engine="openpyxl") as writer:
        pd.DataFrame(
            {
                "name": ["Rahul", "Anjali"],
                "primary_number": ["9876543210", "9123456789"],
                "secondary_number": ["9998887776", ""],
                "district": ["Wayanad", "Kozhikode"],
                "school_code": ["SCH0001", "SCH0002"],
            }
        ).to_excel(writer, sheet_name="Students", index=False)

    return response


download_student_bulk_template.short_description = "Download Student Bulk Template (Excel)"


def delete_selected_students(modeladmin, request, queryset):
    count = queryset.count()
    queryset.delete()
    modeladmin.message_user(request, f"✅ Deleted {count} selected students.", level=messages.SUCCESS)


delete_selected_students.short_description = "Delete Selected Students"


# ==========================
# STUDENT ADMIN (BUTTONS: Download All without selection)
# ==========================
@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    change_list_template = "admin/vistaapp/student/change_list.html"  # ✅ IMPORTANT

    list_display = ("name", "primary_number", "secondary_number", "district", "school")
    search_fields = ("name", "primary_number", "secondary_number")
    list_filter = ("district", "school")
    ordering = ("-id",)
    list_per_page = 100

    actions = [
        download_student_bulk_template,
        export_selected_students,
        delete_selected_students,
        # default Django "Delete selected ..." will also appear automatically
    ]

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "download-all/",
                self.admin_site.admin_view(self.download_all_students),
                name="vistaapp_student_download_all",
            ),
            path(
                "delete-all/",
                self.admin_site.admin_view(self.delete_all_students),
                name="vistaapp_student_delete_all",
            ),
        ]
        return custom_urls + urls

    def download_all_students(self, request):
        df = pd.DataFrame(
            list(
                Student.objects.values(
                    "name",
                    "primary_number",
                    "secondary_number",
                    "district__name",
                    "school__name",
                    "school__school_code",
                )
            )
        )
        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = "attachment; filename=all_students.xlsx"
        df.to_excel(response, index=False)
        return response

    def delete_all_students(self, request):
        count = Student.objects.count()
        Student.objects.all().delete()
        self.message_user(request, f"⚠️ Deleted ALL students ({count}).", level=messages.WARNING)
        return redirect("..")
