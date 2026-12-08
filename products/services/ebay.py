import re
import requests
import os
import requests
from requests.auth import HTTPBasicAuth


EBAY_TOKEN_URL = "https://api.ebay.com/identity/v1/oauth2/token"
EBAY_SEARCH_URL = "https://api.ebay.com/buy/browse/v1/item_summary/search"


def get_ebay_access_token():
    app_id = os.getenv("EBAY_APP_ID")
    cert_id = os.getenv("EBAY_CERT_ID")

    if not app_id or not cert_id:
        raise ValueError("eBay API credentials are missing.")

    response = requests.post(
        EBAY_TOKEN_URL,
        auth=HTTPBasicAuth(app_id, cert_id),
        headers={
            "Content-Type": "application/x-www-form-urlencoded"
        },
        data={
            "grant_type": "client_credentials",
            "scope": "https://api.ebay.com/oauth/api_scope"
        },
        timeout=30
    )

    if not response.ok:
        print("eBay status:", response.status_code)
        print("eBay error:", response.text)
        response.raise_for_status()
    return response.json()["access_token"]





def search_ebay_products(query, limit=20, offset=0):

    token = get_ebay_access_token()

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "X-EBAY-C-MARKETPLACE-ID": "EBAY_CA"
    }

    if not query or not query.strip():
        return []

    query = query.strip()

    # -----------------------------------------
    # 1. Build alternative search queries
    # -----------------------------------------

    search_queries = [query]

    # Detect model numbers such as:
    # S24, SM-S921W, WH-1000XM5, A15, etc.

    model_numbers = re.findall(
        r"\b[A-Z]{1,6}[- ]?\d{2,}[A-Z0-9-]*\b",
        query,
        re.IGNORECASE
    )

    words = query.split()

    # Search using the first word (usually brand)
    # and detected model numbers.
    if model_numbers and words:

        model_query = " ".join(
            [words[0]] + model_numbers
        )

        if model_query.lower() != query.lower():
            search_queries.append(model_query)

    # Remove duplicate queries.
    search_queries = list(dict.fromkeys(search_queries))

    print("\n========== EBAY SEARCH ==========")
    print("Search queries:", search_queries)

    # -----------------------------------------
    # 2. Search each query
    # -----------------------------------------

    all_items = {}
    
    for search_query in search_queries:

        params = {
            "q": search_query,
            "limit": limit,
            "offset": offset,
        }

        try:

            response = requests.get(
                EBAY_SEARCH_URL,
                headers=headers,
                params=params,
                timeout=30
            )

            print("\neBay API status:", response.status_code)
            print("Search query:", search_query)

            if response.status_code != 200:
                print("eBay API error:", response.text)
                continue

            data = response.json()

            items = data.get("itemSummaries", [])

            print("Total listings:", data.get("total", 0))
            print("Listings returned:", len(items))

            # ---------------------------------
            # 3. Merge results without duplicates
            # ---------------------------------

            for item in items:

                item_id = item.get("itemId")

                if not item_id:
                    continue

                if item_id not in all_items:
                    all_items[item_id] = item

        except requests.RequestException as e:

            print(
                "eBay request error:",
                search_query,
                e
            )

    # -----------------------------------------
    # 4. Return combined results
    # -----------------------------------------

    final_items = list(all_items.values())

    print("\nCombined unique listings:", len(final_items))
    print("================================\n")

    return final_items



from urllib.parse import quote


def get_ebay_item(item_id):
    token = get_ebay_access_token()

    item_url = (
        "https://api.ebay.com/buy/browse/v1/item/"
        + quote(item_id, safe="")
    )

    response = requests.get(
        item_url,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "X-EBAY-C-MARKETPLACE-ID": "EBAY_CA"
        },
        timeout=30
    )

    response.raise_for_status()

    return response.json()
