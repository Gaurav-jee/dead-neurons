"""
Dead Neurons — LinkedIn Publisher
Posts approved drafts to the Dead Neurons LinkedIn page via API.
"""

import os
import json
import urllib.request
import urllib.error


class LinkedInPublisher:
    API_BASE = "https://api.linkedin.com/v2"

    def __init__(self, access_token: str = None, org_id: str = None):
        self.token = access_token or os.environ.get("LINKEDIN_ACCESS_TOKEN")
        self.org_id = org_id or os.environ.get("LINKEDIN_ORG_ID")
        if not self.token:
            raise ValueError("Set LINKEDIN_ACCESS_TOKEN environment variable")
        if not self.org_id:
            raise ValueError("Set LINKEDIN_ORG_ID environment variable (your Page's org ID)")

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
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            error_body = e.read().decode()
            raise Exception(f"LinkedIn API error {e.code}: {error_body}")

    def get_org_urn(self) -> str:
        return f"urn:li:organization:{self.org_id}"

    def post_text(self, post_body: str, hashtags: list[str]) -> dict:
        """Post a text-only update to the Dead Neurons page."""
        full_text = post_body.strip()
        if hashtags:
            full_text += "\n\n" + " ".join(hashtags)

        payload = {
            "author": self.get_org_urn(),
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
        """Post text update, then immediately add first comment with source link."""
        post_result = self.post_text(post_body, hashtags)
        post_urn = post_result.get("id", "")

        if first_comment and post_urn:
            comment_payload = {
                "actor": self.get_org_urn(),
                "message": {"text": first_comment},
                "object": post_urn
            }
            try:
                self._request("POST", "socialActions/{post_urn}/comments", comment_payload)
            except Exception as e:
                print(f"Warning: post succeeded but first comment failed: {e}")

        return post_result

    def dry_run(self, post_body: str, hashtags: list[str], first_comment: str):
        """Print what would be posted without actually posting."""
        print("\n" + "="*60)
        print("DRY RUN — would post to Dead Neurons page:")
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
