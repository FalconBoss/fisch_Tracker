# EDIT THIS: put a real contact (email or site) so game.guide can reach you if needed.
CONTACT = "falconertcarter@gmail.com"
USER_AGENT = f"FischTrendTracker/0.1 (personal non-commercial project; contact: {CONTACT})"

BASE = "https://www.game.guide"
LIST_PATH = "/fisch-value-list"
TOP_N_ITEMS = 100          # item pages fetched per run (list page rows are in value order)
DELAY_SECONDS = 4.0        # pause between requests (plus up to 2s random jitter)
TIMEOUT_SECONDS = 30
