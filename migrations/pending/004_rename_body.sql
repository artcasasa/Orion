-- Ready for the next release: rename transcripts.body to content.
BEGIN;
ALTER TABLE transcripts DROP COLUMN body;
ALTER TABLE transcripts ADD COLUMN content text NOT NULL DEFAULT '';
COMMIT;
