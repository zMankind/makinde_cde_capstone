"""Lint-only stand-in for the dbt_utils package so sqlfluff can render models without
installing packages or connecting to Snowflake. Not used by dbt itself."""


def date_spine(datepart, start_date, end_date):
    return f"select dateadd({datepart}, seq4(), {start_date}) as date_day from table(generator(rowcount => 730))"
