"""Actual PostgreSQL grammar parser, NOT execution/RLS verification."""
import json
from pathlib import Path
import pglast


def main():
    migration=Path('supabase/migrations/202611140001_supabase_only.sql')
    text=migration.read_text()
    result={'kind':'PostgreSQL syntax only; no database execution',
            'parser_version':pglast.__version__,'sql_statements':len(pglast.parse_sql(text)),
            'plpgsql_functions':len(pglast.parse_plpgsql(text)),
            'status':'PASS','real_supabase_rls':'BLOCKED: credentials not supplied'}
    path=Path('evidence/experiments/supabase-migration-syntax.json')
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))


if __name__=='__main__':main()
