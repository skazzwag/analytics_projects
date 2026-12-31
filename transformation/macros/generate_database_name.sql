{#-
    Prod: the application subdirectory's +database config in dbt_project.yml
    selects the warehouse database, so each app builds into its own database.
    Other targets (dev-local, agent_dev, ...): always build into the target's
    own database so development boundaries are preserved.
-#}
{% macro generate_database_name(custom_database_name=none, node=none) -%}
    {%- set default_database = target.database -%}
    {%- if target.name == 'prod' and custom_database_name is not none -%}
        {{ custom_database_name | trim }}
    {%- else -%}
        {{ default_database }}
    {%- endif -%}
{%- endmacro %}
