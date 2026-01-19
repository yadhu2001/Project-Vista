from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.templatetags.static import static

from .forms import StudentForm, UploadFileForm
from .models import Student, School, District

import pandas as pd


def register(request):
    """
    ✅ Save student in DB
    ✅ After submit -> open PDF from project static folder (same tab)
    """
    PDF_URL = static("images/Revision_Digest_2026_Bangalore_Set1.pdf")

    if request.method == "POST":
        form = StudentForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect(PDF_URL)  # opens PDF in SAME TAB
    else:
        form = StudentForm()

    return render(request, "register.html", {"form": form})


def load_schools(request):
    district_id = request.GET.get("district")
    schools = School.objects.filter(district_id=district_id)
    return JsonResponse(list(schools.values("id", "name")), safe=False)


def upload_districts(request):
    form = UploadFileForm()

    if request.method == "POST":
        file = request.FILES["file"]
        df = pd.read_excel(file)

        for _, row in df.iterrows():
            District.objects.get_or_create(name=row["district"])

        return redirect("student_list")

    return render(request, "upload.html", {"form": form, "title": "Upload Districts"})


def upload_schools(request):
    form = UploadFileForm()

    if request.method == "POST":
        file = request.FILES["file"]
        df = pd.read_excel(file)

        for _, row in df.iterrows():
            district, _ = District.objects.get_or_create(name=row["district"])
            School.objects.get_or_create(name=row["school"], district=district)

        return redirect("student_list")

    return render(request, "upload.html", {"form": form, "title": "Upload Schools"})


@login_required(login_url="/admin/login/")
def student_list(request):
    students = Student.objects.all().order_by("-id")

    district_id = request.GET.get("district")
    school_id = request.GET.get("school")

    if district_id:
        students = students.filter(district_id=district_id)

    if school_id:
        students = students.filter(school_id=school_id)

    paginator = Paginator(students, 100)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "page_obj": page_obj,
        "districts": District.objects.all(),
        "schools": School.objects.all(),
        "request": request,
    }

    return render(request, "student_list.html", context)


def delete_student(request, id):
    student = get_object_or_404(Student, id=id)
    student.delete()
    return redirect("student_list")


def edit_student(request, id):
    student = get_object_or_404(Student, id=id)

    if request.method == "POST":
        form = StudentForm(request.POST, instance=student)
        if form.is_valid():
            form.save()
            return redirect("student_list")
    else:
        form = StudentForm(instance=student)

    return render(request, "register.html", {"form": form})


def download_all(request):
    data = Student.objects.all().values(
        "name",
        "primary_number",
        "secondary_number",
        "district__name",
        "school__name",
    )

    df = pd.DataFrame(list(data))

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = "attachment; filename=students.xlsx"
    df.to_excel(response, index=False)

    return response


def download_selected(request):
    ids = request.POST.getlist("selected")

    data = Student.objects.filter(id__in=ids).values(
        "name",
        "primary_number",
        "secondary_number",
        "district__name",
        "school__name",
    )

    df = pd.DataFrame(list(data))

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = "attachment; filename=selected_students.xlsx"
    df.to_excel(response, index=False)

    return response
