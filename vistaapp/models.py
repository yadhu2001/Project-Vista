from django.db import models

class District(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class School(models.Model):
    district = models.ForeignKey(District, on_delete=models.CASCADE)
    school_code = models.CharField(max_length=20, blank=True, null=True)  # ✅ optional
    name = models.CharField(max_length=150)

    def __str__(self):
        return f"{self.name} ({self.school_code})" if self.school_code else self.name


class Student(models.Model):
    name = models.CharField(max_length=100)

    primary_number = models.CharField(max_length=15)  # ✅ mandatory
    secondary_number = models.CharField(max_length=15)  # ✅ mandatory

    district = models.ForeignKey(District, on_delete=models.SET_NULL, null=True)
    school = models.ForeignKey(School, on_delete=models.SET_NULL, null=True)

    def __str__(self):
        return self.name
