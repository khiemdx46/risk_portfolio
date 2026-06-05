{% macro generate_cohort_label(open_month_col) %}
    'Month ' || ABS({{ open_month_col }})::VARCHAR || ' ago'
{% endmacro %}
