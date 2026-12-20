from datetime import date

from flask_wtf import FlaskForm
from wtforms import DateField, IntegerField, SelectField, StringField, SubmitField
from wtforms.fields.choices import SelectChoice
from wtforms.validators import DataRequired, Length, NumberRange, Optional


class TransactionForm(FlaskForm):
    type = SelectField(
        "Type",
        choices=(
            SelectChoice("expense", "Expense"),
            SelectChoice("income", "Income"),
        ),
        validators=[DataRequired()],
    )
    amount = IntegerField(
        "Amount (Ks)",
        validators=[
            DataRequired(message="Enter an amount."),
            NumberRange(
                min=1,
                max=9223372036854775807,
                message="Amount must be between 1 and 9,223,372,036,854,775,807 Ks.",
            ),
        ],
    )
    category = StringField(
        "Category",
        validators=[
            DataRequired(message="Enter a category."),
            Length(max=40, message="Category must be 40 characters or fewer."),
        ],
    )
    transaction_date = DateField(
        "Date",
        default=date.today,
        validators=[DataRequired(message="Choose a date.")],
    )
    note = StringField(
        "Note",
        validators=[
            Optional(),
            Length(max=250, message="Note must be 250 characters or fewer."),
        ],
    )
    submit = SubmitField("Save transaction")
