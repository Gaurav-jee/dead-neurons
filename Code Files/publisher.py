"""
Dead Neurons — LinkedIn Publisher (personal profile)
Posts approved drafts to the authenticated user's LinkedIn personal profile via API
(using w_member_social scope). Fetches the personal URN from the /userinfo OIDC endpoint.
"""

import os
import json
import urllib.request
import urllib.error


class LinkedInPublisher:
    API_BASE = "https://api.linkedin.com/v2"

    def __init__(self, access_token: str = None):
        self.token = access_token or os.environ.get("LINKEDIN_ACCESS_TOKEN")
        if not self.token:
            raise ValueError("Set LINKEDIN_ACCESS_TOKEN environment variable")
        self._person_urn = None

    def _request(self, method: str, endpoint: str, body: dict = None) -> dict:
        url = f"{self.API_BASE}/{endpoint}"
        data = json.dumps(body).encode() if body else None
        req = urllib.request.Request(
            url,
            data=data,
            method=method,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
                "LinkedIn-Version": "202401",
                "X-Restli-Protocol-Version": "2.0.0",
            }
        )
        try:
            with urllib.request.urlopen(req) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            error_body = e.read().decode() if hasattr(e, "read") else ""
            raise Exception(f"LinkedIn API error {e.code}: {error_body}")

    def get_person_urn(self) -> str:
        """Fetch and cache the authenticated user's personal URN via /userinfo."""
        if self._person_urn:
            return self._person_urn

        # /userinfo returns an OpenID Connect payload with "sub" containing the user id
        userinfo = self._request("GET", "userinfo")
        sub = userinfo.get("sub")
        if not sub:
            raise Exception("Could not determine LinkedIn user id from /userinfo response")
        self._person_urn = f"urn:li:person:{sub}"
        return self._person_urn

    def post_text(self, post_body: str, hashtags: list[str]) -> dict:
        """Post a text-only update to the authenticated user's personal profile."""
        author_urn = self.get_person_urn()
        full_text = post_body.strip()
        if hashtags:
            full_text += "\n\n" + " ".join(hashtags)

        payload = {
            "author": author_urn,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {"text": full_text},
                    "shareMediaCategory": "NONE"
                }
            },
            "visibility": {
                "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
            }
        }
        result = self._request("POST", "ugcPosts", payload)
        return result

    def post_with_first_comment(self, post_body: str, hashtags: list[str],
                                 first_comment: str) -> dict:
        """Post text update to personal profile, then immediately add first comment with source link."""
        post_result = self.post_text(post_body, hashtags)
        post_urn = post_result.get("id", "")

        if first_comment and post_urn:
            comment_payload = {
                "actor": self.get_person_urn(),
                "message": {"text": first_comment},
                "object": post_urn
            }
            try:
                # ensure we format the endpoint with the returned post URN
                self._request("POST", f"socialActions/{post_urn}/comments", comment_payload)
            except Exception as e:
                print(f"Warning: post succeeded but first comment failed: {e}")

        return post_result

    def dry_run(self, post_body: str, hashtags: list[str], first_comment: str):
        """Print what would be posted without actually posting."""
        print("\n" + "="*60)
        print("DRY RUN — would post to authenticated user's LinkedIn profile:")
        print("="*60)
        print(post_body)
        print()
        print(" ".join(hashtags))
        print()
        print(f"First comment: {first_comment}")
        print("="*60 + "\n")


if __name__ == "__main__":
    pub = LinkedInPublisher()
    pub.dry_run(
        "Nobody's talking about the actually interesting part of this paper.",
        ["#DeadNeurons", "#MachineLearning", "#AIResearch"],
        "Source: https://arxiv.org/... — full paper in the link"
    )
