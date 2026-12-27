"""Enable PostgreSQL btree_gist extension and add overlapping reservation exclusion constraint."""

import django.contrib.postgres.constraints
import django.contrib.postgres.fields.ranges
from django.contrib.postgres.operations import BtreeGistExtension
from django.db import migrations, models


class ConditionalBtreeGistExtension(BtreeGistExtension):
    """Enable btree_gist only on PostgreSQL so SQLite migrations remain unaffected."""

    def database_forwards(self, app_label, schema_editor, from_state, to_state):
        if schema_editor.connection.vendor == "postgresql":
            super().database_forwards(app_label, schema_editor, from_state, to_state)

    def database_backwards(self, app_label, schema_editor, from_state, to_state):
        if schema_editor.connection.vendor == "postgresql":
            super().database_backwards(app_label, schema_editor, from_state, to_state)


class ConditionalAddConstraint(migrations.AddConstraint):
    """Apply PostgreSQL-only constraints when running on PostgreSQL."""

    def database_forwards(self, app_label, schema_editor, from_state, to_state):
        if schema_editor.connection.vendor == "postgresql":
            super().database_forwards(app_label, schema_editor, from_state, to_state)

    def database_backwards(self, app_label, schema_editor, from_state, to_state):
        if schema_editor.connection.vendor == "postgresql":
            super().database_backwards(app_label, schema_editor, from_state, to_state)


class Migration(migrations.Migration):

    dependencies = [
        ("reservations", "0001_initial"),
    ]

    operations = [
        ConditionalBtreeGistExtension(),
        ConditionalAddConstraint(
            model_name="reservation",
            constraint=django.contrib.postgres.constraints.ExclusionConstraint(
                condition=models.Q(
                    ("table_number__isnull", False),
                    models.Q(("status__in", ["Cancelled", "Rejected"]), _negated=True),
                ),
                expressions=[
                    ("table_number", django.contrib.postgres.fields.ranges.RangeOperators.EQUAL),
                    ("booking_date", django.contrib.postgres.fields.ranges.RangeOperators.EQUAL),
                    ("booking_time", django.contrib.postgres.fields.ranges.RangeOperators.EQUAL),
                ],
                name="exclude_overlapping_active_table_reservations",
            ),
        ),
    ]
