"""Static files with content hashes in their names, without brittleness.

The project used ``CompressedStaticFilesStorage``: files kept their plain names
and were cached for 30 days, so after a deploy visitors could keep running
last month's CSS/JS against this month's HTML. The manifest variant renames
every file after its content (``master.4f3a9c1b.css``), which makes it safe to
cache for a year (WhiteNoise marks such files ``immutable``) and guarantees a
changed file is fetched fresh.

Stock manifest storage is unforgiving: one ``{% static %}`` or CSS ``url()``
pointing at a missing file stops ``collectstatic`` or 500s the page. Missing
files here simply keep their plain URL, exactly as before this change.
"""

from whitenoise.storage import CompressedManifestStaticFilesStorage


class ForgivingManifestStaticFilesStorage(CompressedManifestStaticFilesStorage):
    manifest_strict = False

    def hashed_name(self, name, content=None, filename=None):
        try:
            return super().hashed_name(name, content, filename)
        except ValueError:
            return name
