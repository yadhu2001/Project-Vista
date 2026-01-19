from django.urls import path
from . import views

urlpatterns = [
    path("", views.register, name="register"),
    path("ajax/load-schools/", views.load_schools, name="load_schools"),

    path("students/", views.student_list, name="student_list"),
    path("students/delete/<int:id>/", views.delete_student, name="delete_student"),
    path("students/edit/<int:id>/", views.edit_student, name="edit_student"),

    path("upload/districts/", views.upload_districts, name="upload_districts"),
    path("upload/schools/", views.upload_schools, name="upload_schools"),

    path("download/all/", views.download_all, name="download_all"),
    path("download/selected/", views.download_selected, name="download_selected"),
]
