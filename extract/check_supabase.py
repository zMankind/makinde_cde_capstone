"""Read-only smoke test for the Supabase (production) Postgres source.

Lists every user table with its exact name, column count and row count.
Run: python -m extract.check_supabase
"""

from extract.utils.pg import get_connection


def main():
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            select t.table_schema, t.table_name, count(c.column_name) as n_cols
            from information_schema.tables t
            join information_schema.columns c
              on c.table_schema = t.table_schema and c.table_name = t.table_name
            where t.table_type = 'BASE TABLE'
              and t.table_schema not in ('pg_catalog', 'information_schema')
              and t.table_schema not like 'pg_%%'
              and t.table_schema not in ('auth', 'storage', 'realtime', 'vault',
                                         'extensions', 'graphql', 'graphql_public',
                                         'supabase_functions', 'supabase_migrations',
                                         'pgsodium', 'net', 'cron')
            group by 1, 2
            order by 1, 2
            """
        )
        tables = cur.fetchall()
        print(f"{'schema':<10} {'table':<20} {'cols':>4} {'rows':>9}")
        for schema, table, n_cols in tables:
            # Quote identifiers so mixed-case names like "Orders" work.
            cur.execute(f'select count(*) from "{schema}"."{table}"')
            print(f"{schema:<10} {table:<20} {n_cols:>4} {cur.fetchone()[0]:>9}")


if __name__ == "__main__":
    main()
