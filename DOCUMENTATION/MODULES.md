# Dépendances entre modules
- GAME/core/main.gd dépend des autoloads Settings et QualityProfiles.
- Settings dépend de QualityProfiles (détection automatique). Le choix manuel est prioritaire.
- PROFILES est autonome. WORLD, CAMPAIGN, UI s'appuieront sur QualityProfiles.
