-- A plain name's words in alphabetical order, so a person given last name
-- first ("Okafor, Riley") reads the same as "Riley Okafor".
{% macro sorted_words(column) -%}
    array_to_string(list_sort(string_split({{ column }}, ' ')), ' ')
{%- endmacro %}
