from calendar import month_name

from django import forms

from .models import PaymentSchedule


class DashboardMonthFilterForm(forms.Form):
    month = forms.TypedChoiceField(
        choices=[(month, month_name[month]) for month in range(1, 13)],
        coerce=int,
    )
    year = forms.TypedChoiceField(choices=(), coerce=int)

    def __init__(self, *args, years, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["year"].choices = [(year, year) for year in years]
        for field in self.fields.values():
            field.widget.attrs["class"] = "field"


class ScheduleFilterForm(forms.Form):
    SORT_CHOICES = (
        ("due_asc", "Due date (earliest)"),
        ("due_desc", "Due date (latest)"),
        ("amount_desc", "Amount (highest)"),
        ("amount_asc", "Amount (lowest)"),
        ("company", "Company name"),
    )

    q = forms.CharField(required=False)
    due_from = forms.DateField(required=False)
    due_to = forms.DateField(required=False)
    posted_from = forms.DateField(required=False)
    posted_to = forms.DateField(required=False)
    min_amount = forms.DecimalField(required=False, min_value=0)
    max_amount = forms.DecimalField(required=False, min_value=0)
    sort = forms.ChoiceField(required=False, choices=SORT_CHOICES)


class PaymentScheduleForm(forms.ModelForm):
    class Meta:
        model = PaymentSchedule
        fields = [
            "company_name",
            "work_posted_date",
            "due_date",
            "description",
            "amount",
            "advance_amount",
        ]
        widgets = {
            "company_name": forms.TextInput(attrs={"placeholder": "e.g. Bloom Beauty Co."}),
            "work_posted_date": forms.DateInput(attrs={"type": "date"}),
            "due_date": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(
                attrs={"rows": 4, "placeholder": "Campaign, deliverables, notes..."}
            ),
            "amount": forms.NumberInput(attrs={"step": "0.01", "min": "0.01"}),
            "advance_amount": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "field"

    def clean(self):
        cleaned_data = super().clean()
        amount = cleaned_data.get("amount")
        advance_amount = cleaned_data.get("advance_amount")
        if amount is not None and advance_amount is not None and advance_amount > amount:
            self.add_error("advance_amount", "Advance can't be greater than the total amount.")
        return cleaned_data
