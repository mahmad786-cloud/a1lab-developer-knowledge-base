# 📂 SQL — A1Lab Developer Knowledge Base (Part 1/1)

> Live Forum Category: **[SQL on A1Lab Forum](https://forum.a1lab.tech/c/sql)** | Guides in this part: **47** / **47** | Last Synced: `2026-12-08 05:51 UTC`

---

- **[How do you set a column cell value to NULL in SQL Server Management Studio (SSMS)?](https://forum.a1lab.tech/post/846/set-column-cell-value-null-sql-server-management-studio-ssms)** *(2026-11-30)*
  > In SQL Server Management Studio (SSMS), you can set a column cell value to NULL either directly in the Edit Top 200 Rows grid by pressing Ctrl + 0 (or right-clicking the cell and choosing NULL), or by running...
- **[How do you insert a properly formatted datetime literal into SQL Server?](https://forum.a1lab.tech/post/845/insert-properly-formatted-datetime-literal-sql-server)** *(2026-11-30)*
  > To insert a properly formatted date or datetime literal into SQL Server (T-SQL) without regional/date-format ambiguity (MDY vs.
- **[How do you sort SQL query results by multiple columns using ORDER BY?](https://forum.a1lab.tech/post/844/sort-sql-query-results-multiple-columns-using-order)** *(2026-11-30)*
  > o sort SQL query results by multiple columns in SQL Server (T-SQL), list the columns in priority order inside the ORDER BY clause, separated by commas, and specify ASC (ascending, default) or DESC (descending)...
- **[How do you select the very last record in an SQL table?](https://forum.a1lab.tech/post/843/select-very-last-record-sql-table)** *(2026-11-30)*
  > In SQL, tables do not have an inherent row order unless you define one with an ORDER BY clause—so selecting the "very last record" means ordering by a deterministic column (such as an IDENTITY primary key, a...
- **[What is the most efficient way to convert SQL rows into columns using PIVOT or CASE?](https://forum.a1lab.tech/post/842/most-efficient-way-convert-sql-rows-columns-using-pivot-case)** *(2026-11-30)*
  > In SQL Server (T-SQL) and across relational engines in general, conditional aggregation (SUM(CASE WHEN ... THEN ... ELSE 0 END) or MAX(CASE WHEN ... THEN ...
- **[How do you select all rows from one SQL table that do not exist in another table?](https://forum.a1lab.tech/post/841/select-all-rows-one-sql-table-not-exist-another-table)** *(2026-11-30)*
  > o select all rows from one SQL table that do not exist in another table, use LEFT JOIN ... WHERE right_table.key IS NULL or NOT EXISTS (SELECT 1 FROM right_table WHERE ...).
- **[How do you choose output values conditionally in an SQL SELECT statement using CASE or IF?](https://forum.a1lab.tech/post/839/choose-output-values-conditionally-sql-select-statement-using-case-if)** *(2026-11-30)*
  > Inside a SQL SELECT statement, use CASE (CASE WHEN ... THEN ... ELSE ... END)—not procedural IF ... ELSE statements—to choose output values conditionally per row. In SQL Server (T-SQL), procedural IF ...
- **[How do you join three or more tables cleanly inside an SQL View?](https://forum.a1lab.tech/post/838/join-three-more-tables-cleanly-inside-sql-view)** *(2026-11-30)*
  > To join three or more tables cleanly inside an SQL view, use explicit JOIN ... ON clauses (preferring LEFT JOIN over LEFT OUTER JOIN), qualify every column with a consistent table alias, project only the...
- **[What is the performance and behavior difference between UNION and UNION ALL in SQL?](https://forum.a1lab.tech/post/837/performance-behavior-difference-between-union-union-all-sql)** *(2026-11-30)*
  > UNION ALL concatenates result sets directly without deduplication or sorting, making it faster and lighter on memory and tempdb.
- **[How do you rename an existing column in a SQL Server table using sp_rename?](https://forum.a1lab.tech/post/836/rename-existing-column-sql-server-table-using-sp-rename)** *(2026-11-30)*
  > To rename an existing column in a SQL Server table using sp_rename, pass the schema-qualified table and current column name as @objname, the new column name as @newname, and 'COLUMN' as @objtype:
- **[How do you write multiple conditions in an SQL CASE WHEN statement?](https://forum.a1lab.tech/post/835/write-multiple-conditions-sql-case-statement)** *(2026-11-30)*
  > To write multiple conditions in an SQL CASE WHEN expression, combine predicates using boolean logical operators (AND, OR, NOT) inside individual WHEN branches, or chain multiple WHEN branches so evaluation...
- **[How do you view all active user connections and sessions in SQL Server?](https://forum.a1lab.tech/post/834/view-all-active-user-connections-sessions-sql-server)** *(2026-11-30)*
  > To view all active user connections and sessions in SQL Server (T-SQL), query sys.dm_exec_sessions joined with sys.dm_exec_connections and sys.dm_exec_requests, filtering for user sessions (is_user_process =...
- **[How do you format and convert a DateTime value to VarChar in SQL Server?](https://forum.a1lab.tech/post/833/format-convert-datetime-value-varchar-sql-server)** *(2026-11-30)*
  > To format and convert a DATETIME (or DATETIME2) value to VARCHAR in SQL Server (T-SQL), use CONVERT(VARCHAR(length), value, style_code) for fast, deterministic standard formats, or FORMAT(value, 'pattern') for...
- **[How do you convert an INT column or value to VARCHAR in SQL?](https://forum.a1lab.tech/post/832/convert-int-column-value-varchar-sql)** *(2026-11-30)*
  > To convert an INT column or literal value to VARCHAR in SQL Server (T-SQL), use CAST(expression AS VARCHAR(length)) (ANSI standard, portable across SQL engines) or CONVERT(VARCHAR(length), expression) (T-SQL...
- **[How do you temporarily toggle IDENTITY_INSERT ON and OFF in SQL Server?](https://forum.a1lab.tech/post/831/temporarily-toggle-identity-insert-off-sql-server)** *(2026-11-30)*
  > To insert explicit values into an IDENTITY column in SQL Server (T-SQL), set SET IDENTITY_INSERT schema.table_name ON;, explicitly list all target columns (including the identity column) in your INSERT...
- **[How do you extract only the Month and Year from an SQL DATE or DATETIME column?](https://forum.a1lab.tech/post/830/extract-only-month-year-sql-date-datetime-column)** *(2026-11-30)*
  > To extract only the month and year from a DATE, DATETIME, DATETIME2, or DATETIMEOFFSET column in SQL, use the functions provided by your SQL dialect—most commonly YEAR() + MONTH() or FORMAT() in SQL Server...
- **[How do you list all table names inside a specific database using an SQL query?](https://forum.a1lab.tech/post/829/list-all-table-names-inside-specific-database-using-sql-query)** *(2026-11-30)*
  > To list all table names inside a specific database in SQL, query the system catalog views or INFORMATION_SCHEMA.TABLES for that database—most commonly in SQL Server (T-SQL) using sys.tables (or...
- **[How do you fix SQL Server "Conversion failed when converting date and/or time from character string?](https://forum.a1lab.tech/post/828/fix-sql-server-conversion-failed-converting-date-time-character-string)** *(2026-11-30)*
  > To fix SQL Server's "Conversion failed when converting date and/or time from character string" error, find the string value or literal being implicitly or explicitly cast to DATE, DATETIME, DATETIME2...
- **[How do you select the row with MAX(column) partitioned by another column in MySQL](https://forum.a1lab.tech/post/827/select-row-max-column-partitioned-another-column-mysql)** *(2026-11-30)*
  > To select the full row containing the maximum value of a column within each partition (group) in MySQL, use a window function such as ROW_NUMBER(), RANK(), or DENSE_RANK() with OVER (PARTITION BY ...
- **[How do you query MongoDB using wildcard matching equivalent to SQL LIKE?](https://forum.a1lab.tech/post/826/query-mongodb-using-wildcard-matching-equivalent-sql-like)** *(2026-11-30)*
  > To query MongoDB with wildcard matching equivalent to SQL LIKE, use the $regex query operator (or a regular expression literal /.../ in mongosh and supported drivers) inside find() or an aggregation $match...
- **[How do you select only the first row within each GROUP BY group in SQL?](https://forum.a1lab.tech/post/825/select-only-first-row-within-each-group-group-sql)** *(2026-11-30)*
  > o select the first row within each group in SQL, pair a window function such as ROW_NUMBER() with a PARTITION BY clause instead of relying on GROUP BY alone.
- **[How do you reseed and reset an IDENTITY column after deleting rows in SQL Server?](https://forum.a1lab.tech/post/822/reseed-reset-identity-column-after-deleting-rows-sql-server)** *(2026-11-30)*
  > In SQL Server (T-SQL), you reseed or reset an IDENTITY column using DBCC CHECKIDENT ('schema.table_name', RESEED, new_reseed_value).
- **[How do you select COUNT(*) combined with DISTINCT values in SQL?](https://forum.a1lab.tech/post/821/select-count-combined-distinct-values-sql)** *(2026-11-30)*
  > In SQL, you combine total row counts and unique-value counts in the same query by placing **COUNT(*) alongside COUNT(DISTINCT column_name) (or COUNT(DISTINCT expr)**) inside a SELECT statement.
- **[How do you properly escape single quotes inside string literals in SQL Server?](https://forum.a1lab.tech/post/820/properly-escape-single-quotes-inside-string-literals-sql-server)** *(2026-11-30)*
  > In SQL Server (T-SQL), single quotes (') delimit string literals, so to include a literal single quote inside a string, double the single quote ('')—never use a backslash (\'), which SQL Server treats as a...
- **[What is the difference between NOT IN and NOT EXISTS in SQL performance and NULL handling?](https://forum.a1lab.tech/post/819/difference-between-not-not-exists-sql-performance-null-handling)** *(2026-11-30)*
  > In SQL, NOT EXISTS is generally safer and faster than NOT IN when checking for non-matching rows because NOT EXISTS handles NULL values intuitively, whereas NOT IN returns zero rows whenever the subquery or...
- **[How do you reset the AUTO_INCREMENT counter value in a MySQL table?](https://forum.a1lab.tech/post/818/reset-auto-increment-counter-value-mysql-table)** *(2026-11-30)*
  > To reset the AUTO_INCREMENT counter in MySQL, use ALTER TABLE table_name AUTO_INCREMENT = N; where N is the next integer value you want assigned to the next inserted row.
- **[How do you create a temporary table using SELECT INTO from a CTE query in SQL Server?](https://forum.a1lab.tech/post/817/create-temporary-table-using-select-cte-query-sql-server)** *(2026-11-30)*
  > In SQL Server (T-SQL), you cannot write WITH cte AS (...) SELECT ... INTO #temp FROM cte; directly because a Common Table Expression (CTE) must be immediately followed by a single SELECT, INSERT, UPDATE...
- **[How do you query SQL Server records with dates greater than a specific date?](https://forum.a1lab.tech/post/816/query-sql-server-records-dates-greater-than-specific-date)** *(2026-11-30)*
  > To query SQL Server records with dates strictly greater than a specific date, use the > operator with an unambiguous ISO date literal (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS) in the WHERE clause.
- **[Is there any difference between LEFT JOIN and LEFT OUTER JOIN in SQL?](https://forum.a1lab.tech/post/815/there-any-difference-between-left-join-left-outer-join-sql)** *(2026-11-30)*
  > No—LEFT JOIN and LEFT OUTER JOIN are 100% identical in behavior, syntax meaning, and query execution across SQL dialects (including SQL Server/T-SQL, PostgreSQL, MySQL, Oracle, and SQLite).
- **[What is the most secure way to prevent SQL injection in PHP using PDO and prepared statements?](https://forum.a1lab.tech/post/814/most-secure-way-prevent-sql-injection-php-using-pdo-prepared-statements)** *(2026-11-30)*
  > The most secure way to prevent SQL injection in PHP using PDO is to enable true prepared statements (PDO::ATTR_EMULATE_PREPARES => false), configure exceptions on errors (PDO::ATTR_ERRMODE =>...
- **[How do you delete rows using an INNER JOIN in SQL Server?](https://forum.a1lab.tech/post/813/delete-rows-using-inner-join-sql-server)** *(2026-11-30)*
  > In SQL Server (T-SQL), you delete rows from a target table based on matching conditions in another table by specifying the target table or alias right after DELETE and joining the tables in the FROM clause...
- **[How does SQL GROUP BY work when grouping across multiple columns?](https://forum.a1lab.tech/post/812/sql-group-work-grouping-across-multiple-columns)** *(2026-11-30)*
  > When you group across multiple columns in SQL (GROUP BY col1, col2, ...), SQL creates one group for each unique combination of values across all listed columns—not separate groups per column.
- **[How do you perform an UPDATE statement using a JOIN in SQL Server (T-SQL)?](https://forum.a1lab.tech/post/811/perform-update-statement-using-join-sql-server-t-sql)** *(2026-11-30)*
  > In SQL Server (T-SQL), you update rows based on data from another table by specifying the target alias or table name in the UPDATE clause and joining tables in the FROM clause (UPDATE target_alias SET ...
- **[How do you limit rows returned by an Oracle SQL query after applying ORDER BY?](https://forum.a1lab.tech/post/762/limit-rows-returned-oracle-sql-query-after-applying-order)** *(2026-11-30)*
  > In Oracle SQL, use the ANSI FETCH FIRST n ROWS ONLY clause (introduced in Oracle 12c) after ORDER BY to limit rows cleanly.
- **[What is the exact difference between INNER JOIN and OUTER JOIN in SQL?](https://forum.a1lab.tech/post/758/exact-difference-between-inner-join-outer-join-sql)** *(2026-11-30)*
  > An INNER JOIN returns only rows where matching join keys exist in both tables, dropping unmatched rows from either side.
- **[How do you search for specific text inside all stored procedures in SQL Server?](https://forum.a1lab.tech/post/755/search-specific-text-inside-all-stored-procedures-sql-server)** *(2026-11-30)*
  > To search for specific text inside all stored procedures in SQL Server, query system catalog views such as sys.sql_modules joined with sys.procedures (or sys.objects), or call the built-in system stored...
- **[How do you write an SQL query to select records between two specific dates?](https://forum.a1lab.tech/post/752/write-sql-query-select-records-between-two-specific-dates)** *(2026-11-30)*
  > To select records between two specific dates in SQL, use either a half-open range (>= and <)—which is strongly recommended when working with DATETIME or timestamp columns—or the BETWEEN operator for inclusive...
- **[Why can't you use OR directly with a CASE expression value in SQL and how do you fix it?](https://forum.a1lab.tech/post/750/t-use-directly-case-expression-value-sql-fix)** *(2026-11-30)*
  > In SQL, writing CASE status WHEN 'A' OR 'B' THEN ... does not match rows where status is 'A' or 'B' because a simple CASE expression compares the target expression (status) for equality (=) against each WHEN...
- **[How do you query and list all column names of a table in SQL Server?](https://forum.a1lab.tech/post/748/query-list-all-column-names-table-sql-server)** *(2026-11-30)*
  > To combine text values from multiple SQL rows into a single delimited string (such as comma-separated values), use an aggregate string-concatenation function paired with GROUP BY (or window OVER (...) when...
- **[How do you concatenate text values from multiple SQL rows into a single comma-separated string?](https://forum.a1lab.tech/post/740/concatenate-text-values-multiple-sql-rows-single-comma-separated-string)** *(2026-11-30)*
  > To combine text values from multiple SQL rows into a single delimited string (such as comma-separated values), use an aggregate string-concatenation function paired with GROUP BY (or window OVER (...) when...
- **[How do you use INSERT INTO ... SELECT FROM to copy query results into a table in SQL](https://forum.a1lab.tech/post/738/use-insert-select-copy-query-results-table-sql)** *(2026-11-30)*
  > Use INSERT INTO target_table (col1, col2, ...) SELECT expr1, expr2, ... FROM source_table WHERE ... to copy rows returned by a SELECT query into an existing table.
- **[How do you add a new column with a DEFAULT value constraint to an existing SQL Server table?](https://forum.a1lab.tech/post/736/add-new-column-default-value-constraint-existing-sql-server-table)** *(2026-11-30)*
  > To add a new column with a DEFAULT value constraint to an existing SQL Server table, use ALTER TABLE ... ADD column_name data_type CONSTRAINT constraint_name DEFAULT default_value.
- **[How do you extract only the date portion from a SQL Server DateTime column?](https://forum.a1lab.tech/post/735/extract-only-date-portion-sql-server-datetime-column)** *(2026-11-30)*
  > To extract only the date portion from a DATETIME or DATETIME2 column in SQL Server, use CAST(column_name AS DATE) or CONVERT(DATE, column_name).
- **[What is the safest way to find and delete duplicate rows in an SQL table?](https://forum.a1lab.tech/post/734/safest-way-find-delete-duplicate-rows-sql-table)** *(2026-11-30)*
  > The safest way to find and delete duplicate rows in SQL is to first inspect duplicates with a SELECT using GROUP BY or ROW_NUMBER(), back up or stage the affected rows, test inside a transaction (BEGIN...
- **[How do you write conditional IF...THEN logic inside an SQL SELECT statement using CASE WHEN?](https://forum.a1lab.tech/post/733/write-conditional-if-then-logic-inside-sql-select-statement-using-case)** *(2026-11-30)*
  > In SQL, the CASE WHEN expression provides conditional IF...THEN...ELSE logic inside a SELECT statement (as well as in WHERE, ORDER BY, and GROUP BY clauses).
- **[How do you filter rows in an SQL SELECT WHERE clause when a field contains specific words?](https://forum.a1lab.tech/post/732/filter-rows-sql-select-clause-field-contains-specific-words)** *(2026-11-30)*
  > To filter rows in an SQL SELECT statement when a text column contains specific words, use LIKE with % wildcards for simple substring or word-boundary patterns, REGEXP / SIMILAR TO / regex operators for true...
- **[How do you run an SQL UPDATE statement using values from a SELECT query?](https://forum.a1lab.tech/post/506/run-sql-update-statement-using-values-select-query)** *(2026-11-29)*
  > To update rows in an SQL table using values from a SELECT query, use a JOIN, a correlated subquery, or a Common Table Expression (CTE) depending on your SQL dialect and how many columns or tables you are...
