#!/bin/sh
# Prints the number of rows and a checksum of each table: summary.sh URL
#
# Two databases with the same data give the same text. It shows no data.
set -euo pipefail

psql "$1" --quiet --no-align --tuples-only --set=ON_ERROR_STOP=1 <<'SQL'
set timezone to 'UTC';
select format(
  'select %L, count(*), md5(coalesce(string_agg(t::text, chr(10) order by t::text collate "C"), %L)) from %I.%I t',
  tablename, '', schemaname, tablename
) from pg_tables where schemaname = 'public' order by tablename collate "C" \gexec
SQL
