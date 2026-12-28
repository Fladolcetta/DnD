-- The chosen class skills, as a JSON list. Skills from the race are added when a character is read.
ALTER TABLE characters ADD COLUMN skills TEXT NOT NULL DEFAULT '[]';

-- Characters used to get every skill of their class, so they keep them
UPDATE characters SET skills = CASE dnd_class
    WHEN 'Barbarian' THEN '["Animal Handling", "Athletics", "Intimidation", "Nature", "Perception", "Survival"]'
    WHEN 'Bard' THEN '["Acrobatics", "Performance", "Persuasion"]'
    WHEN 'Cleric' THEN '["History", "Insight", "Medicine", "Persuasion", "Religion"]'
    WHEN 'Druid' THEN '["Arcana", "Animal Handling", "Insight", "Medicine", "Nature", "Perception", "Religion", "Survival"]'
    WHEN 'Fighter' THEN '["Acrobatics", "Animal Handling", "Athletics", "History", "Insight", "Intimidation", "Perception", "Survival"]'
    WHEN 'Monk' THEN '["Acrobatics", "Athletics", "History", "Insight", "Religion", "Stealth"]'
    WHEN 'Paladin' THEN '["Athletics", "Insight", "Intimidation", "Medicine", "Persuasion", "Religion"]'
    WHEN 'Ranger' THEN '["Animal Handling", "Athletics", "Insight", "Investigation", "Nature", "Perception", "Stealth", "Survival"]'
    WHEN 'Rogue' THEN '["Acrobatics", "Athletics", "Deception", "Insight", "Intimidation", "Investigation", "Perception", "Performance", "Persuasion", "Sleight of Hand", "Stealth"]'
    WHEN 'Sorcerer' THEN '["Arcana", "Deception", "Insight", "Intimidation", "Persuasion", "Religion"]'
    WHEN 'Warlock' THEN '["Arcana", "Deception", "History", "Intimidation", "Investigation", "Nature", "Religion"]'
    WHEN 'Wizard' THEN '["Arcana", "History", "Insight", "Investigation", "Medicine", "Religion"]'
    ELSE '[]'
END;
