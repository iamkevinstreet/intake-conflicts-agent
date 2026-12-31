-- A party's name in the plain form the app compares names in
-- (backend/src/intake_agent/core/names.py): lower case, no punctuation, no
-- leading "the" and no legal form at the end, so "Acme Logistics, L.L.C." and
-- "ACME LOGISTICS" read the same. A name that is only a legal form keeps a word.
{% macro plain_name(column) -%}
    regexp_replace(
        regexp_replace(
            trim(regexp_replace(
                regexp_replace(
                    replace(replace(lower({{ column }}), '&', ' and '), '.', ''),
                    '[^\pL\pN\s]', ' ', 'g'
                ),
                '\s+', ' ', 'g'
            )),
            '^the (.+)$', '\1'
        ),
        '( (llc|inc|incorporated|corp|corporation|co|company|llp|lp|ltd|limited|plc|pllc|pc|group))+$',
        ''
    )
{%- endmacro %}
