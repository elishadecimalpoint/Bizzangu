"""Move the three starter articles from the website code into the database."""
from django.db import migrations
from django.utils import timezone

POSTS = [
    ("Work out your landed cost before you list a product", "landed-cost-before-listing",
     "Supplier price is only the start. Here is how to add shipping, fees and refunds to see your real margin.",
     "Many new sellers price a product by doubling the supplier price. That ignores shipping, marketplace or payment fees, packaging, advertising and refunds, and it is why so many stores sell a lot but make little.\n\n"
     "Start with the supplier's unit price and add the shipping cost per unit. Then add the fees your sales channel charges, typically a percentage of the selling price. Finally, allow for refunds and returns based on your category's history.\n\n"
     "The difference between your selling price and that total is your gross contribution. If it does not cover advertising and leave a profit, the product is not ready to list. On the Bizzangu platform, every product shows this calculation automatically from its supplier offers."),
    ("Why we only use official marketplace integrations", "why-official-integrations",
     "Sharing passwords with an agency is risky. Official authorisation is safer for you and for your account.",
     "Marketplaces such as Amazon, eBay and Shopify provide authorisation flows that let a service provider access only what it needs, without ever seeing your password.\n\n"
     "You approve access from your own account, you can see exactly which permissions were granted, and you can revoke access at any time. Your account stays in your name and under your control.\n\n"
     "Bizzangu Connect is built entirely on these official flows. Tokens are stored encrypted, each client's connections are isolated, and every synchronisation is logged."),
    ("Dropshipping on marketplaces: know the rules first", "dropshipping-rules",
     "Amazon and eBay both allow dropshipping, but only under conditions. Here is what to check.",
     "Marketplaces generally require you to be the seller of record, to identify yourself on packing slips and invoices, and to remain responsible for returns and customer service.\n\n"
     "Buying from another retailer and having them ship directly to your customer is often not allowed. Working with a supplier who ships unbranded parcels on your behalf usually is, provided you meet the other rules.\n\n"
     "Always read the current policy for each marketplace before listing supplier-fulfilled products. Policies change, and breaking them can cost you your account."),
]


def seed(apps, schema_editor):
    BlogPost = apps.get_model("cms", "BlogPost")
    for title, slug, excerpt, body in POSTS:
        BlogPost.objects.get_or_create(slug=slug, defaults={"title": title, "excerpt": excerpt, "body": body,
                                                            "status": "published", "published_at": timezone.now()})


class Migration(migrations.Migration):
    dependencies = [("cms", "0001_initial")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
