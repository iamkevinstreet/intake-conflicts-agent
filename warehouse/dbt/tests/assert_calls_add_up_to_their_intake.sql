-- An intake's published totals are its calls' own: how many of each kind, the
-- tokens, and the cost to a millionth of a dollar.
select
    i.intake_key,
    i.run_id,
    i.scenario_id
from {{ ref('stg_evaluations__intakes') }} as i
inner join {{ ref('int_intakes__calls') }} as c on c.intake_key = i.intake_key
where
    i.steps != c.model_calls
    or i.tool_calls != c.tool_calls
    or i.input_tokens != c.input_tokens
    or i.output_tokens != c.output_tokens
    or abs(coalesce(i.cost_usd, 0) - c.cost_usd) > 0.0000005 + 1e-9
