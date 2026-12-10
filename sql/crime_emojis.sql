-- Emojis shown after a crime title. Edit rows with SQL; posts pick changes up the next time they're made.
-- pattern is a case-insensitive PostgreSQL regular expression matched against the title. Emojis from
-- every matching row are joined in id order, each emoji once.
CREATE TABLE IF NOT EXISTS crime_emojis (
    id      serial PRIMARY KEY,
    pattern text NOT NULL UNIQUE,
    emojis  text NOT NULL,
    note    text
);

-- Starting rules (the monorepo's emojis.json), loaded only into an empty table.
INSERT INTO crime_emojis (pattern, emojis)
SELECT * FROM (VALUES
    ('02|NOS', '🚗🧪💨'),
    ('auto|vehicle|conveyance|motor|mv', '🚗'),
    ('cannabis', '🌿🚬'),
    ('(\W|^)(dl|lic|license|ident|id)(\W|$)', '🆔🚫'),
    ('drug', '💊💉'),
    ('dui', '🍸🚗'),
    ('dwelling|domestic', '🏠'),
    ('fire[^a]|arson', '🔥'),
    ('flee', '🏃💨'),
    ('fraud', '💸'),
    ('grand', '💎'),
    ('grocery cart', '🛒'),
    ('imprisonment', '⛓️'),
    ('laser', '🔦'),
    ('liquor', '🥃'),
    ('loiter|prowl', '🧍'),
    ('mischief', '😈'),
    ('petty|petit', '💵'),
    ('phone', '📞'),
    ('reckless|(hit and run)', '💥🚗'),
    ('robbery', '💰'),
    ('scooter', '🛴⚡'),
    ('siren', '🚨'),
    ('tools', '⚒️'),
    ('traffic', '🚗🚓'),
    ('trespass', '🚧🚫'),
    ('written', '📄'),
    ('cyber', '💻'),
    ('embezzlement|laundering', '💸💼'),
    ('forgery', '🖋️📄'),
    ('graffiti|vandalism', '🖌️🏢'),
    ('identity theft', '🙎💻'),
    ('jaywalking', '🚶🚦'),
    ('shoplifting', '🛍️'),
    ('speeding', '🚗💨')
) AS seed (pattern, emojis)
WHERE NOT EXISTS (SELECT 1 FROM crime_emojis);

-- emojis_for('PETIT THEFT OF A BICYCLE') -> '💰🚲' (whatever the rules give). Readers call it in their
-- queries; they need SELECT on crime_emojis.
CREATE OR REPLACE FUNCTION emojis_for(title text) RETURNS text LANGUAGE sql STABLE AS $$
    SELECT coalesce(string_agg(emoji, '' ORDER BY first_seen), '')
    FROM (
        SELECT c.emoji, min(e.id::bigint * 1000 + c.position) AS first_seen
        FROM crime_emojis e,
             regexp_split_to_table(e.emojis, '') WITH ORDINALITY AS c (emoji, position)
        WHERE title ~* e.pattern
        GROUP BY c.emoji
    ) found
$$;
