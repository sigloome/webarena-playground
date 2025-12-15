import argparse
import csv
import json
import os
import re
from collections import defaultdict


def load_tasks(input_path: str):
    if not os.path.exists(input_path):
        # Fallback to test.raw.json if test.json doesn't exist
        raw_path = os.path.join(os.path.dirname(input_path), "test.raw.json")
        if not os.path.exists(raw_path):
            raise FileNotFoundError(
                f"Input file not found: {input_path} or {raw_path}"
            )
        input_path = raw_path

    with open(input_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("Expected a JSON array of task objects")
    return data


def categorize_template(t: str):
    s = t.lower()

    # Site Content & Theme
    if ("preview the" in s and "theme" in s) or ("change the page title" in s):
        return (
            "Site Content & Theme",
            "Preview or adjust site theme and page titles.",
        )

    # Reporting
    if (
        ("generate a" in s and "report" in s)
        or (s.startswith("create an") and "report" in s)
        or (s.startswith("create a") and "report" in s)
        or ("monthly count of successful orders" in s)
    ):
        return (
            "Reporting",
            "Create or present operational reports and monthly order metrics.",
        )

    # Sales Analytics
    if (
        "best-selling product" in s
        or "best-selling brand" in s
        or "best-selling product type" in s
        or "top {{n}} search terms" in s
        or "brands appear most frequently among the top search terms" in s
        or "total number of items sold in the most recent {{k}} orders" in s
    ):
        return (
            "Sales Analytics",
            "Analyze top products, brands, types, and search trends.",
        )

    # Reviews Analytics
    if (
        "number of reviews" in s
        or re.search(r"total count of .* reviews", s)
        or "reasons why customers like" in s
        or "key aspects that the customers don't like" in s
        or "expressed dissatisfaction" in s
        or re.search(r"how many reviews our shop received", s)
    ):
        return (
            "Reviews Analytics",
            "Measure review counts and extract sentiment-driven insights.",
        )

    # Review Moderation
    if "approve the positive reviews" in s or s.startswith("delete all"):
        return (
            "Review Moderation",
            "Approve or delete reviews to curate store feedback.",
        )

    # Customer Analytics
    if (
        "which customer has completed" in s
        or "which customer(s) has completed" in s
        or "which customer has placed" in s
        or s.startswith("show all customers")
        or s.startswith("find the customer name and email")
        or "most unhappy with" in s
        or "most cancellations" in s
    ):
        return (
            "Customer Analytics",
            "Identify customer activity, satisfaction, and cancellation patterns.",
        )

    # Order Analytics
    if (
        "total payment amount of the last" in s
        or "compare the payment difference" in s
        or re.search(r"get the .* of the .* order", s)
        or "lookup orders that are" in s
    ):
        return (
            "Order Analytics",
            "Analyze order attributes, statuses, and payment differences.",
        )

    # Order Operations
    if (
        s.startswith("cancel order ")
        or s.startswith("notify ")
        or s.startswith("update order #")
        or s.startswith("modify the address of order #")
    ):
        return (
            "Order Operations",
            "Perform operational actions on orders (cancel, notify, update).",
        )

    # Catalog & Inventory Operations
    if (
        "mark all" in s
        and "on sale" in s
        or s.startswith("disable ")
        or s.startswith("update the product description")
        or s.startswith("update the description of")
        or s.startswith("make all ")
        and "out of stock" in s
        or s.startswith("add a new")
        and "option" in s
        or s.startswith("add new")
        and "option" in s
        or s.startswith("add a simple product named")
        or "update the stock" in s
        or "update the inventory" in s
        or s.startswith("draft a new marketing price rule")
        or re.search(r"\b(action|increase|decrease|change) the price of ", s)
    ):
        return (
            "Catalog & Inventory Operations",
            "Create, update, or adjust products, stock, pricing, and options.",
        )

    return ("Uncategorized", "Uncategorized or unsupported template.")


def build_template_index(tasks):
    # Aggregate task IDs by exact intent_template string
    index = defaultdict(list)
    for t in tasks:
        tpl = str(t.get("intent_template", "")).strip()
        tid = t.get("task_id")
        if tpl:
            index[tpl].append(tid)
    return index


def write_csv(output_path: str, rows):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["cluster", "job_summary", "template", "task_ids"])
        for r in rows:
            writer.writerow(r)


def write_grouped_csv(output_path: str, grouped_rows):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "cluster",
                "job_summary",
                "first_task_id",
                "task_ids",
                "templates",
                "template_count",
            ]
        )
        for r in grouped_rows:
            writer.writerow(r)


def main():
    parser = argparse.ArgumentParser(
        description="Cluster intent templates and export CSV"
    )
    parser.add_argument(
        "--input", default="config_files/test.json", help="Path to test.json"
    )
    parser.add_argument(
        "--output",
        default="zsy_doc/template_clusters.csv",
        help="Output CSV path",
    )
    parser.add_argument(
        "--grouped-output",
        default="zsy_doc/template_cluster_groups.csv",
        help="Output CSV path for grouped clusters",
    )
    args = parser.parse_args()

    tasks = load_tasks(args.input)
    index = build_template_index(tasks)

    # Only keep templates explicitly specified by the user
    allowed_templates = set(
        [
            "What is the top-{{n}} best-selling product in {{year}}",
            "What is the top-{{n}} best-selling brand in {{period}}",
            "What is the top-{{n}} best-selling product type in {{period}}",
            "What are the top-{{n}} best-selling product in {{year}}",
            "What are the top-{{n}} best-selling product in {{period}}",
            'Tell me the the number of reviews that our store received by far that mention term "{{term}}"',
            "List the top {{n}} search terms in my store",
            "Which customer has completed the {{quantifier}} number of orders in the entire history?",
            "Which customer(s) has completed the {{quantifier}} number of orders in the entire history?",
            "Which customer has placed {{number}} orders in the entire history?",
            "What is the total count of {{status}} reviews amongst all the reviews?",
            "Telll me the grand total of invoice {{id}}.",
            "Presents the monthly count of successful orders {{period}} in MM:COUNT format",
            "Show me the customers who have expressed dissatisfaction with {{product}}?",
            "Show me the name of the customers who have expressed dissatisfaction with {{product}}",
            "Show me the name of the customers who have expressed dissatisfaction with {{product}}?",
            "Tell me the reasons why customers like {{product}}",
            "What brands appear most frequently among the top search terms?",
            "What's the total number of items sold in the most recent {{k}} orders?",
            "Show all customers",
            "Give me the {{Attribute}} of the products that have {{N}} units left",
            "Get the total payment amount of the last {{N}} {{status}} orders",
            "Compare the payment difference of the last {{N}} {{status_1}} orders and {{status_2}} orders",
            "Get the {{attribute}} of the {{status}} order",
            "Find the customer name and email with phone number {{PhoneNum}}",
            "What are the key aspects that the customers don't like about {{product}}",
            "Show me the {{information}} of the customer who is the most unhappy with {{product}}",
            "Tell me the {{attribute}} of the customer who has the most cancellations in the history",
            "How many reviews our shop received {{time}}?",
            "Preview the {{name}} theme for my shop",
            "Mark all {{brand}} shirts on sale",
            "Disable {{product}} from the site, they are facing some quality issues.",
            "Update the product description of {{product}} to highlight the real user positive reviews by quoting the comments",
            "Cancel order {{id}}",
            'Change the page title of "{{old-heading}}" page on my site to "{{heading}}".',
            'Notify {{name}} in their most recent pending order with message "{{message}}"',
            "Update order #{{order}} with the {{service}} tracking number {{tracking}}",
            "Make all {{product}} as out of stock",
            "Modify the address of order #{{order_id}} to {{address}}",
            "Update the description of {{product}} to highlight the real user positive reviews by quoting the comments",
            "Add a new {{option}} option {{value}} to the {{base_setting}} of {{product}}",
            "Add a new {{option}} {{value}} to {{base_setting}} of {{product}}",
            "Add a new {{option}} {{value}} to {{base_setting}} {{product}}",
            "Add new {{option}} {{value}} to {{base_setting}} of {{product}}",
            "Lookup orders that are {{status}}",
            "Add a simple product named {{product}} with {{stock}} in stock, available in size {{size}} and color {{color}}, priced at ${{price}}",
            "Draft a new marketing price rule for {{topic}} that offers {{rule}} for all customers",
            "Today is 3/15/2023, generate a {{report}} {{time_span}}",
            "Create an {{type}} report from {{start_date}} to {{end_date}}",
            "Create a {{type}} report from {{start_date}} to {{end_date}}",
            "{{quantity}} {{product}} arrived, update the stock",
            "We've received {{quantity}} {{product}}, please update the inventory.",
            "We've received {{quantity}}, update the inventory.",
            "Approve the positive reviews to display in our store.",
            "Delete all {{review_type}}",
            "{{action}} the price of {{config}} by {{amount}}",
        ]
    )

    rows = []
    for tpl, ids in sorted(index.items(), key=lambda kv: kv[0].lower()):
        if tpl not in allowed_templates:
            continue
        cluster, summary = categorize_template(tpl)
        ids_str = ",".join(
            str(i) for i in sorted([i for i in ids if i is not None])
        )
        rows.append([cluster, summary, tpl, ids_str])

    write_csv(args.output, rows)
    print(f"Wrote {len(rows)} template clusters to {args.output}")

    # Build grouped clusters ordered by first task id
    clusters = defaultdict(
        lambda: {
            "summary": None,
            "task_ids": set(),
            "templates": set(),
        }
    )
    for tpl, ids in sorted(index.items(), key=lambda kv: kv[0].lower()):
        if tpl not in allowed_templates:
            continue
        cluster, summary = categorize_template(tpl)
        clusters[cluster]["summary"] = summary
        clusters[cluster]["templates"].add(tpl)
        for i in ids:
            if i is not None:
                clusters[cluster]["task_ids"].add(int(i))

    # Prepare rows ordered by first task id
    grouped_rows = []
    sortable = []
    for cname, data in clusters.items():
        if not data["task_ids"]:
            # Skip clusters without task IDs
            continue
        first_id = min(data["task_ids"]) if data["task_ids"] else None
        sortable.append((first_id, cname, data))

    for first_id, cname, data in sorted(sortable, key=lambda x: (x[0], x[1])):
        task_ids_sorted = ",".join(str(i) for i in sorted(data["task_ids"]))
        templates_sorted = " | ".join(sorted(data["templates"]))
        grouped_rows.append(
            [
                cname,
                data["summary"],
                first_id,
                task_ids_sorted,
                templates_sorted,
                len(data["templates"]),
            ]
        )

    write_grouped_csv(args.grouped_output, grouped_rows)
    print(
        f"Wrote {len(grouped_rows)} grouped clusters to {args.grouped_output} ordered by first task id"
    )


if __name__ == "__main__":
    main()
