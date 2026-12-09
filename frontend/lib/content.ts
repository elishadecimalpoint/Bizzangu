/** Corporate website content. Edit here to change copy across the site. */

export const company = {
  name: "Bizzangu",
  legalName: "Bizzangu Technologies",
  tagline: "Your business. Your way.",
  email: process.env.NEXT_PUBLIC_CONTACT_EMAIL || "hello@bizzangu.com",
  phone: process.env.NEXT_PUBLIC_CONTACT_PHONE || "",
  location: "Nairobi, Kenya · Serving the USA, UK, Canada, Australia and Europe",
};

export type Service = {
  slug: string;
  title: string;
  short: string;
  division: "Commerce" | "Digital" | "Analytics" | "Solutions";
  intro: string;
  includes: string[];
  outcomes: string[];
};

export const services: Service[] = [
  {
    slug: "commerce", title: "E-commerce & Dropshipping Management", division: "Commerce",
    short: "Day-to-day running of your online store, from listings to delivery.",
    intro: "We operate your store as an extension of your team: products, pricing, orders, suppliers and customer care, with clear reporting every week.",
    includes: ["Product listing and catalogue upkeep", "Order processing and supplier coordination", "Customer service inbox and returns",
      "Pricing and margin monitoring", "Weekly performance reports"],
    outcomes: ["Orders handled within one business day", "Fewer missed or duplicate orders", "A clear view of profit per product"],
  },
  {
    slug: "shopify-management", title: "Shopify Management", division: "Commerce",
    short: "Store administration, apps, themes and catalogue care for Shopify merchants.",
    intro: "Keep your Shopify store tidy, fast and selling. We manage products, collections, apps and order workflows so you can focus on growth.",
    includes: ["Product and collection management", "Theme and app configuration", "Inventory and order workflows", "Store audits and fixes"],
    outcomes: ["A consistent, well-structured catalogue", "Faster fulfilment", "Fewer app conflicts"],
  },
  {
    slug: "woocommerce-management", title: "WooCommerce Management", division: "Commerce",
    short: "WordPress store administration, updates, plugins and performance.",
    intro: "We look after your WooCommerce store end to end: products, orders, plugin updates, backups and speed.",
    includes: ["Product and order administration", "Plugin and core updates with backups", "Performance and security checks", "Payment and shipping setup"],
    outcomes: ["A secure, up-to-date store", "Reliable checkout", "Less time spent on maintenance"],
  },
  {
    slug: "marketplace-management", title: "Amazon & eBay Management", division: "Commerce",
    short: "Listings, orders and seller performance on the big marketplaces.",
    intro: "Through official marketplace integrations, we manage listings, orders and fulfilment updates while you keep full control of your seller account.",
    includes: ["Listing creation and optimisation", "Order and tracking updates", "Seller performance monitoring", "Returns handling within marketplace rules"],
    outcomes: ["Healthy seller metrics", "Accurate stock and tracking", "One dashboard for every channel"],
  },
  {
    slug: "product-research", title: "Product & Market Research", division: "Commerce",
    short: "Find products worth selling and know your numbers before you list.",
    intro: "We research demand, competition, supplier options and landed costs so every product you launch has a clear margin.",
    includes: ["Niche and demand research", "Competitor pricing review", "Landed-cost and margin modelling", "Shortlists with supplier options"],
    outcomes: ["Fewer products that don't sell", "Realistic pricing", "Documented decisions"],
  },
  {
    slug: "supplier-management", title: "Supplier Management & Sourcing", division: "Solutions",
    short: "Sourcing, quotations and supplier performance across Alibaba, AliExpress and direct manufacturers.",
    intro: "We run structured sourcing requests, compare quotations, check samples and track supplier performance over time.",
    includes: ["Sourcing requests and RFQs", "Quotation comparison", "Sample and quality checks", "Supplier performance records"],
    outcomes: ["Better unit costs", "Dependable suppliers", "A full procurement trail"],
  },
  {
    slug: "order-management", title: "Order Management", division: "Solutions",
    short: "Verified payments, supplier fulfilment and tracking, every order traced.",
    intro: "Every order follows a controlled lifecycle: payment verified, supplier confirmed, shipped, delivered, with full history.",
    includes: ["Payment verification", "Supplier order placement", "Tracking updates to customers and marketplaces", "Refund and return processing"],
    outcomes: ["No unpaid orders shipped", "Customers always know where their order is", "Audit-ready records"],
  },
  {
    slug: "digital-development", title: "Website & Software Development", division: "Digital",
    short: "Business websites, online stores and custom integrations.",
    intro: "We design and build fast, secure websites, stores and integrations using modern, maintainable technology.",
    includes: ["Corporate websites", "Store builds and migrations", "API integrations", "Ongoing maintenance agreements"],
    outcomes: ["A professional online presence", "Systems that talk to each other", "Predictable maintenance costs"],
  },
  {
    slug: "analytics", title: "Analytics & Reporting", division: "Analytics",
    short: "Sales, margin and performance dashboards built on your real data.",
    intro: "We turn your orders, costs and marketing spend into clear dashboards and reports, so decisions are based on numbers, not guesses.",
    includes: ["Sales and margin dashboards", "Product and channel performance", "Monthly management reports", "Power BI and custom reporting"],
    outcomes: ["Know which products make money", "Spot problems early", "Reports your team actually reads"],
  },
  {
    slug: "automation", title: "Business Process Automation", division: "Solutions",
    short: "Remove repetitive work with reliable automations.",
    intro: "We automate the repetitive parts of e-commerce operations: order routing, notifications, data syncs and reports.",
    includes: ["Workflow mapping", "Python and Make automations", "Data synchronisation", "Monitoring and error alerts"],
    outcomes: ["Hours saved every week", "Fewer manual errors", "Processes that scale"],
  },
];

export const divisions = [
  { name: "Bizzangu Commerce", text: "Online retail, dropshipping, Shopify, WooCommerce and marketplace operations.", slug: "commerce" },
  { name: "Bizzangu Digital", text: "Website development, store development, integrations and digital services.", slug: "digital-development" },
  { name: "Bizzangu Analytics", text: "Business intelligence, sales analytics, reporting and performance monitoring.", slug: "analytics" },
  { name: "Bizzangu Solutions", text: "Outsourcing, business process management, automation and operational support.", slug: "automation" },
];

export const packages = [
  { name: "Starter", price: "From $300", period: "/month", for: "New or small stores",
    features: ["One store or channel", "Up to 50 products managed", "Order processing", "Email support", "Monthly report"] },
  { name: "Growth", price: "From $750", period: "/month", for: "Growing multi-channel sellers", featured: true,
    features: ["Up to three channels", "Up to 300 products", "Supplier coordination", "Customer support inbox", "Weekly reports & dashboard access"] },
  { name: "Enterprise", price: "Custom", period: "", for: "Established brands",
    features: ["Unlimited channels", "Dedicated operations team", "Analytics & automation", "Custom integrations", "Service-level agreement"] },
];

export const steps = [
  { title: "Discovery call", text: "We learn how your business runs today and what you want to improve." },
  { title: "Proposal & onboarding", text: "A clear scope and price. You connect your stores securely, with no passwords shared." },
  { title: "We run operations", text: "Our team manages products, orders, suppliers and support on the Bizzangu platform." },
  { title: "Report & improve", text: "Regular reports and reviews so performance keeps getting better." },
];

export const reasons = [
  { title: "Official integrations", text: "We connect through marketplace-approved authorisation. Your passwords are never shared." },
  { title: "Your data stays yours", text: "Each client's data is isolated, encrypted where it matters, and every action is logged." },
  { title: "Numbers you can trust", text: "Dashboards are calculated from real orders and costs, never estimates." },
  { title: "Cost-effective expertise", text: "A skilled team in Kenya working your hours, at a fraction of local hiring costs." },
];

export const portfolio = [
  { title: "Bizzangu Store", tag: "Demonstration retail store", text: "Our own home-organisation store, used to prove every workflow: sourcing, pricing, checkout, fulfilment and support.", link: "store" },
  { title: "Bizzangu Operations Platform", tag: "Proprietary software", text: "Multi-client operations platform: catalogue, suppliers, orders, support, finance and marketplace connections in one place.", link: "app" },
  { title: "Bizzangu Connect", tag: "Integration engine", text: "Official connections to WooCommerce, Shopify, eBay and Amazon, with order import and tracking updates.", link: "" },
];

export const faqs = [
  { q: "Where is Bizzangu based?", a: "We are a Kenyan company serving businesses in the USA, UK, Canada, Australia and Europe. We work remotely and overlap with your business hours." },
  { q: "Do I need to give you my store or marketplace password?", a: "No. We use each platform's official authorisation, so you approve access from your own account and can revoke it at any time." },
  { q: "Which platforms do you work with?", a: "Shopify, WooCommerce, Amazon and eBay for selling; Alibaba, AliExpress and direct manufacturers for sourcing." },
  { q: "How do contracts work?", a: "Most clients choose a monthly service package. We also offer fixed-price projects and hourly professional services." },
  { q: "Can I see my data?", a: "Yes. Every client gets a login to the Bizzangu platform with their own orders, products, suppliers, reports and support requests." },
  { q: "How quickly can we start?", a: "Typically within one to two weeks of agreeing the scope, depending on the number of stores and products." },
];

export const posts = [
  { slug: "landed-cost-before-listing", title: "Work out your landed cost before you list a product", date: "2026-11-10",
    excerpt: "Supplier price is only the start. Here is how to add shipping, fees and refunds to see your real margin.",
    body: ["Many new sellers price a product by doubling the supplier price. That ignores shipping, marketplace or payment fees, packaging, advertising and refunds, and it is why so many stores sell a lot but make little.",
      "Start with the supplier's unit price and add the shipping cost per unit. Then add the fees your sales channel charges, typically a percentage of the selling price. Finally, allow for refunds and returns based on your category's history.",
      "The difference between your selling price and that total is your gross contribution. If it does not cover advertising and leave a profit, the product is not ready to list. On the Bizzangu platform, every product shows this calculation automatically from its supplier offers."] },
  { slug: "why-official-integrations", title: "Why we only use official marketplace integrations", date: "2026-10-22",
    excerpt: "Sharing passwords with an agency is risky. Official authorisation is safer for you and for your account.",
    body: ["Marketplaces such as Amazon, eBay and Shopify provide authorisation flows that let a service provider access only what it needs, without ever seeing your password.",
      "You approve access from your own account, you can see exactly which permissions were granted, and you can revoke access at any time. Your account stays in your name and under your control.",
      "Bizzangu Connect is built entirely on these official flows. Tokens are stored encrypted, each client's connections are isolated, and every synchronisation is logged."] },
  { slug: "dropshipping-rules", title: "Dropshipping on marketplaces: know the rules first", date: "2026-09-30",
    excerpt: "Amazon and eBay both allow dropshipping, but only under conditions. Here is what to check.",
    body: ["Marketplaces generally require you to be the seller of record, to identify yourself on packing slips and invoices, and to remain responsible for returns and customer service.",
      "Buying from another retailer and having them ship directly to your customer is often not allowed. Working with a supplier who ships unbranded parcels on your behalf usually is, provided you meet the other rules.",
      "Always read the current policy for each marketplace before listing supplier-fulfilled products. Policies change, and breaking them can cost you your account."] },
];
