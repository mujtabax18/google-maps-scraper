"""Read-only aggregations for the Explore graphs; no Qt or database access."""
from collections import Counter
from datetime import timedelta
from statistics import mean

from .area_analysis import categories, number
from .timefilter import parse_time


def top_counts(counts, labels, limit=7):
    return [(labels[key], count) for key, count in
            sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:limit]]


def rating_buckets(values):
    counts = Counter()
    for value in values:
        rating = number(value, 0, 5)
        if rating is None or rating == 0:
            counts['Unknown'] += 1
        elif rating < 2:
            counts['< 2'] += 1
        elif rating < 3:
            counts['2–<3'] += 1
        elif rating < 4:
            counts['3–<4'] += 1
        elif rating < 4.5:
            counts['4–<4.5'] += 1
        else:
            counts['4.5–5'] += 1
    return [(key, counts[key]) for key in ('< 2', '2–<3', '3–<4', '4–<4.5', '4.5–5', 'Unknown')]


def discovery_series(dates):
    """Calendar periods in UTC, including zero-count gaps; at most 12 points."""
    if not dates:
        return [], 'No valid discovery dates in the matching records.'
    first, last = min(dates), max(dates)
    if (last - first).days < 12:
        counts = Counter(dates)
        return [(day.isoformat(), counts[day]) for day in
                (first + timedelta(days=i) for i in range((last-first).days + 1))], 'Businesses by saved discovery day (UTC).'
    start, end = first.year * 12 + first.month - 1, last.year * 12 + last.month - 1
    if end - start < 12:
        counts = Counter(d.year * 12 + d.month - 1 for d in dates)
        return [(f'{i//12:04d}-{i%12+1:02d}', counts[i]) for i in range(start, end+1)], 'Businesses by saved discovery month (UTC).'
    # Longer histories use full calendar years, or consecutive multi-year buckets.
    span = last.year - first.year + 1
    width = (span + 11) // 12
    counts = Counter((d.year - first.year) // width for d in dates)
    result = []
    for i in range((span + width - 1) // width):
        year = first.year + i * width
        stop = min(year + width - 1, last.year)
        result.append((str(year) if year == stop else f'{year}–{stop}', counts[i]))
    return result, 'Businesses by saved discovery year (UTC); multi-year groups for long histories.'


def build_graph_data(businesses, reviews):
    """Summarize the exact matching business and associated saved-review records."""
    n = len(businesses)
    category_counts, category_names = Counter(), {}
    districts, district_names, statuses, volumes = Counter(), {}, Counter(), Counter()
    coverage = Counter()
    ratings, dates = [], []
    reported = known_review_counts = 0
    for row in businesses:
        for key, label in categories(row).items():
            category_names.setdefault(key, label)
            category_counts[key] += 1
        name = str(row.get('neighborhood') or '').strip()
        if name:
            key = name.casefold()
            district_names.setdefault(key, name)
            districts[key] += 1
        status = str(row.get('business_status') or '').strip().upper()
        statuses[{'OPERATIONAL': 'Operational', 'CLOSED_TEMPORARILY': 'Temporarily closed',
                  'CLOSED_PERMANENTLY': 'Permanently closed'}.get(status, 'Other' if status else 'Unknown')] += 1
        for field in ('email', 'phone', 'website'):
            if str(row.get(field) or '').strip():
                coverage[field] += 1
        rating = number(row.get('rating'), 0, 5)
        if rating is not None and rating > 0:
            ratings.append(rating)
        count = number(row.get('review_count'))
        if count is None or not count.is_integer():
            volumes['Unknown'] += 1
        else:
            count = int(count)
            reported += count
            known_review_counts += 1
            label = '0' if count == 0 else '1–9' if count < 10 else '10–49' if count < 50 else '50–99' if count < 100 else '100–499' if count < 500 else '500+'
            volumes[label] += 1
        try:
            instant = parse_time(str(row.get('added') or ''))
        except (ValueError, OverflowError):
            instant = None
        if instant:
            dates.append(instant.date())
    review_stars = Counter()
    for row in reviews:
        rating = number(row.get('rating'), 1, 5)
        review_stars[str(int(rating)) + ' ★' if rating is not None and rating.is_integer() else 'Unknown'] += 1
    trend, trend_note = discovery_series(dates)
    return {
        'business_count': n, 'average_rating': mean(ratings) if ratings else None,
        'rated_count': len(ratings), 'reported_reviews': reported,
        'known_review_counts': known_review_counts, 'saved_reviews': len(reviews),
        'categories': top_counts(category_counts, category_names),
        'category_total': len(category_counts),
        'districts': top_counts(districts, district_names),
        'district_missing': n - sum(districts.values()),
        'ratings': rating_buckets(row.get('rating') for row in businesses),
        'statuses': [(key, statuses[key]) for key in ('Operational', 'Temporarily closed', 'Permanently closed', 'Other', 'Unknown') if statuses[key]],
        'contacts': [(field.title(), coverage[field]) for field in ('email', 'phone', 'website')],
        'volumes': [(key, volumes[key]) for key in ('0', '1–9', '10–49', '50–99', '100–499', '500+', 'Unknown')],
        'review_stars': [(key, review_stars[key]) for key in ('1 ★', '2 ★', '3 ★', '4 ★', '5 ★', 'Unknown')],
        'trend': trend, 'trend_note': trend_note, 'missing_dates': n-len(dates),
    }
