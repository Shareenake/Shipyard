
from shipyard.github.auth import generate_app_jwt

from shipyard.github.client import (
    list_app_installations,
    create_installation_token,
    list_pull_requests,
)

# Step 1: Authenticate as GitHub App
jwt_token = generate_app_jwt()
print("GitHub App authentication successful")

# Step 2: Retrieve installation
installations = list_app_installations(jwt_token)

if not installations:
    raise RuntimeError("No GitHub App installations found.")

installation_id = installations[0]["id"]
print(f"Installation ID: {installation_id}")

# Step 3: Generate installation access token
token_data = create_installation_token(
    jwt_token,
    installation_id,
)

print("Installation token generated successfully")

# Step 4: Retrieve Pull Requests
owner = "Shareenake"
repo = "shipyard-devops-bot"

prs = list_pull_requests(
    token_data["token"],
    owner,
    repo,
)

print("\nPull request retrieval successful")
print("Total open PRs:", len(prs))

# Step 5: Display PR details
for pr in prs:
    print(
        f"PR #{pr['number']}: {pr['title']} | "
        f"Author: {pr['user']['login']} | "
        f"Branch: {pr['head']['ref']}"
    )
