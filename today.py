"""Redraw the profile card with the latest numbers from the GitHub API."""
import http.client
import json
import os
import time
import urllib.error
import urllib.request

import card

# Fine-grained personal access token with All Repositories access.
# Repository permissions: read:Contents, read:Metadata
ACCESS_TOKEN = os.environ.get('ACCESS_TOKEN')
USER_NAME = os.environ.get('USER_NAME', 'skittlegit')

API_URL = 'https://api.github.com/graphql'
ATTEMPTS = 3
RETRYABLE = {429, 500, 502, 503, 504}

USER_QUERY = 'query($login: String!) { user(login: $login) { id } }'

# `mine` counts only the user's own commits, so no history has to be walked for it.
OVERVIEW_QUERY = '''
query($login: String!, $id: ID!, $cursor: String) {
    user(login: $login) {
        contributionsCollection {
            contributionCalendar {
                totalContributions
                weeks { contributionDays { date contributionCount } }
            }
        }
        repositories(first: 100, after: $cursor, ownerAffiliations: [OWNER, COLLABORATOR, ORGANIZATION_MEMBER]) {
            nodes {
                nameWithOwner
                stargazerCount
                primaryLanguage { name }
                owner { login }
                defaultBranchRef { target { ... on Commit { mine: history(author: {id: $id}) { totalCount } } } }
            }
            pageInfo { endCursor hasNextPage }
        }
    }
}'''


def graphql(query, **variables):
    """Run a GraphQL query, retrying network failures and temporary errors."""
    request = urllib.request.Request(
        API_URL,
        data=json.dumps({'query': query, 'variables': variables}).encode(),
        headers={'Authorization': f'Bearer {ACCESS_TOKEN}', 'Content-Type': 'application/json'},
    )
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                body = json.load(response)
            break
        except urllib.error.HTTPError as error:
            if error.code not in RETRYABLE or attempt == ATTEMPTS:
                raise
        except (OSError, http.client.HTTPException):
            if attempt == ATTEMPTS:
                raise
        time.sleep(2 ** attempt)

    if body.get('errors'):
        raise RuntimeError(f"GitHub returned errors: {body['errors']}")
    return body['data']


def fetch_overview(user_id):
    """Contribution calendar and every repository, in one query per 100 repositories."""
    user, repos, cursor = None, [], None
    while True:
        page = graphql(OVERVIEW_QUERY, login=USER_NAME, id=user_id, cursor=cursor)['user']
        user = user or page
        repos += page['repositories']['nodes']
        info = page['repositories']['pageInfo']
        if not info['hasNextPage']:
            return user, repos
        cursor = info['endCursor']


def main():
    if not ACCESS_TOKEN:
        raise SystemExit('ACCESS_TOKEN is required to query the GitHub GraphQL API')

    user_id = graphql(USER_QUERY, login=USER_NAME)['user']['id']
    user, repos = fetch_overview(user_id)
    owned = [r for r in repos if r['owner']['login'].lower() == USER_NAME.lower()]
    heads = [(r['defaultBranchRef'] or {}).get('target') for r in repos]
    # Notebooks are Python, so they don't count as a language of their own.
    languages = {r['primaryLanguage']['name'] for r in owned if r['primaryLanguage']} - {'Jupyter Notebook'}
    calendar = user['contributionsCollection']['contributionCalendar']

    data = {
        'commits': sum(h['mine']['totalCount'] for h in heads if h),
        'repos': len(owned),
        'languages': len(languages),
        'stars': sum(r['stargazerCount'] for r in owned),
        'contributions': calendar['totalContributions'],
        'active_days': sum(d['contributionCount'] > 0 for w in calendar['weeks'] for d in w['contributionDays']),
    }
    card.write_all({**data, 'weeks': calendar['weeks']})
    print(data)


if __name__ == '__main__':
    main()
