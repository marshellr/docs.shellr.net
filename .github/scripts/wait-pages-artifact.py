"""Wait for this run's exact uploaded artifact; never deploy an unrelated artifact."""
import json
import os
import re
import time
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, file, code, message, headers, new_url):
        return None


def ready(body, expected):
    matches = [item for item in body.get('artifacts', []) if item.get('id') == expected and item.get('name') == 'github-pages' and item.get('expired') is False and item.get('size_in_bytes', 0) > 0]
    return len(matches) == 1


def wait(fetch, expected, delay=time.sleep):
    for _ in range(12):
        delay(2)
        try:
            if ready(fetch(), expected):
                return True
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return False


def main():
    repository, run = os.environ['GITHUB_REPOSITORY'], os.environ['GITHUB_RUN_ID']
    expected = os.environ['PAGES_ARTIFACT_ID']
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repository) or not run.isdigit() or not expected.isdigit():
        raise ValueError('invalid_pages_context')
    url = 'https://api.github.com/repos/' + repository + '/actions/runs/' + run + '/artifacts?name=github-pages'
    opener = build_opener(NoRedirect())
    headers = {'Authorization': 'Bearer ' + os.environ['GH_TOKEN'], 'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28'}
    previous = {}

    def fetch():
        nonlocal previous
        try:
            with opener.open(Request(url, headers=headers), timeout=5) as response:
                content = response.read(131073)
                if len(content) > 131072:
                    raise ValueError('artifact_metadata_too_large')
                previous = json.loads(content)
                if response.headers.get('ETag'):
                    headers['If-None-Match'] = response.headers['ETag']
                return previous
        except HTTPError as error:
            if error.code == 304:
                return previous
            raise

    if not wait(fetch, int(expected)):
        raise ValueError('uploaded_pages_artifact_not_visible')
    print('The exact uploaded Pages artifact is visible and unexpired')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError):
        raise SystemExit('Pages artifact readiness not established; publication stopped') from None
