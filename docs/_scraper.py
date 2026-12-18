"""Image scraper of the gallery: matplotlib's, with the empty space cut."""

from sphinx_gallery.scrapers import matplotlib_scraper


def tight_scraper(block, block_vars, gallery_conf):
    """Save each figure with a tight box, so cards show the table, not margins."""
    return matplotlib_scraper(
        block, block_vars, gallery_conf, bbox_inches="tight", pad_inches=0.08
    )
