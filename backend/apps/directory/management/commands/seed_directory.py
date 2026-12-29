import json
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.dateparse import parse_date

from apps.blog.models import BlogCategory, BlogPost
from apps.directory.data import articles, clinic_prices, site, treatments
from apps.directory.importing import import_records
from apps.directory.models import (
    FAQ, DataSource, HomepageSection, Location, Redirect, SiteConfiguration, StaticPage, Treatment, TreatmentPrice,
)

DATA = Path(__file__).resolve().parents[2] / 'data'


class Command(BaseCommand):
    help = (
        'Add places, treatments, articles, pages and researched prices. Only adds what is missing: '
        'anything already in the database, including edits, is left alone.'
    )

    def add_arguments(self, parser):
        parser.add_argument('--publish', action='store_true', help='Publish what is added instead of leaving it as drafts.')

    @transaction.atomic
    def handle(self, *args, publish, **options):
        self.added = {}
        self.locations()
        by_slug = self.treatments(publish)
        self.articles(by_slug, publish)
        self.site(publish)
        self.clinics(by_slug, publish)
        for name, count in self.added.items():
            self.stdout.write(f'{name}: {count} added')
        if not publish:
            self.stdout.write('Added as drafts. Review them in the admin, or run again with --publish on an empty database.')

    def add(self, model, lookup, defaults):
        obj, created = model.objects.get_or_create(**lookup, defaults=defaults)
        key = model._meta.verbose_name_plural
        self.added[key] = self.added.get(key, 0) + created
        return obj, created

    def locations(self):
        for row in json.loads((DATA / 'locations.json').read_text(encoding='utf-8')):
            row = dict(row)
            parent = row.pop('parent', None)
            row['parent'] = Location.objects.get(slug=parent) if parent else None
            self.add(Location, {'slug': row.pop('slug')}, row)

    def treatments(self, publish):
        for order, row in enumerate(treatments.TREATMENTS):
            row = dict(row)
            faqs = row.pop('faqs')
            obj, created = self.add(Treatment, {'slug': row.pop('slug')}, {**row, 'order': order * 10, 'is_published': publish})
            if created:
                self.faqs(faqs, treatment=obj)
        return {t.slug: t for t in Treatment.objects.all()}

    def faqs(self, pairs, **target):
        for order, (question, answer) in enumerate(pairs):
            self.add(FAQ, {'question': question, **target}, {'answer': answer, 'order': order})

    def articles(self, by_slug, publish):
        categories = {name: self.add(BlogCategory, {'name': name}, {'order': i})[0] for i, name in enumerate(articles.CATEGORIES)}
        for row in articles.ARTICLES:
            row = dict(row)
            faqs = row.pop('faqs')
            row['category'] = categories[row['category']]
            row['treatment'] = by_slug.get(row['treatment'])
            obj, created = self.add(BlogPost, {'slug': row.pop('slug')}, {**row, 'status': 'published' if publish else 'draft'})
            if created:
                self.faqs(faqs, article=obj)

    def site(self, publish):
        SiteConfiguration.load()
        for slug, (title, content) in site.PAGES.items():
            self.add(StaticPage, {'slug': slug}, {'title': title, 'content': content, 'is_published': publish})
        for order, key in enumerate(site.SECTIONS):
            self.add(HomepageSection, {'key': key}, {'order': order * 10, 'is_visible': key not in site.HIDDEN})
        for old, new in site.REDIRECTS.items():
            self.add(Redirect, {'old_path': old}, {'new_path': new})
        self.faqs(site.FAQS)

    def clinics(self, by_slug, publish):
        for row in clinic_prices.CLINICS:
            row = dict(row)
            url, prices = row.pop('url'), row.pop('prices')
            existed = DataSource.objects.filter(source_type='clinic_website', external_id=url).exists()
            row['treatments'] = sorted({p[0] for p in prices} | set(row.get('treatments', [])))
            row['source'] = {'source_type': 'clinic_website', 'external_id': url, 'url': url}
            import_records([row], publish)
            if existed:
                continue
            clinic = DataSource.objects.get(source_type='clinic_website', external_id=url).clinic
            for slug, label, kind, low, high, unit, conditions in prices:
                price = TreatmentPrice(
                    clinic=clinic, treatment=by_slug[slug], label=label, price_type=kind, price_min=low, price_max=high,
                    unit=unit, conditions=conditions, source_type='clinic_website', source_url=url,
                    verified_on=parse_date(clinic_prices.CHECKED), is_published=publish,
                )
                price.full_clean()
                price.save()
                self.added['treatment prices'] = self.added.get('treatment prices', 0) + 1
