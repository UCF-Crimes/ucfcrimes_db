-- Words that title casing must not change, e.g. UCFPD (not "Ucfpd") or McCulloch (not "Mcculloch").
-- Posters turn upper-case titles, campuses and addresses into Title Case word by word; a word listed
-- here (as it appears upper case in the source) is written as `written` instead. Edit with SQL.
-- Readers need SELECT on title_words.
CREATE TABLE IF NOT EXISTS title_words (
    word    text PRIMARY KEY CHECK (word = upper(word)),
    written text NOT NULL,
    note    text
);

-- Starting words (the monorepo's title_exceptions.json), loaded only into an empty table.
INSERT INTO title_words (word, written)
SELECT * FROM (VALUES ('MCCULLOCH', 'McCulloch'), ('UCF', 'UCF'), ('UCFPD', 'UCFPD')) AS seed (word, written)
WHERE NOT EXISTS (SELECT 1 FROM title_words);
