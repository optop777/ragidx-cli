# ragidx-cli

A small keyword index for local notes. It walks a folder of Markdown and
text files, stores term frequencies in SQLite, and answers top-k lookups.

## Usage

```
python -m ragidx build notes/ --db idx.db
python -m ragidx query "cname alias" --db idx.db --top-k 3
```
