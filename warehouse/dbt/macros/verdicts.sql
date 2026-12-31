-- How strict a verdict is, so the strictest of several can be taken: a
-- conflict is stricter than a review, a review than clear.
{% macro strictness(column) -%}
    case {{ column }} when 'conflict' then 2 when 'review' then 1 when 'clear' then 0 end
{%- endmacro %}

-- The verdict of a strictness.
{% macro verdict_of(column) -%}
    case {{ column }} when 2 then 'conflict' when 1 then 'review' when 0 then 'clear' end
{%- endmacro %}
