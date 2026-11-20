CREATE INDEX transcripts_speaker_idx ON transcripts (speaker);
CREATE INDEX transcripts_created_at_idx ON transcripts (created_at DESC);
CREATE INDEX summaries_transcript_idx ON summaries (transcript_id);
