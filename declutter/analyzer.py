"""Claude API integration for file organization analysis."""

import json
import os
from pathlib import Path

from anthropic import Anthropic
from dotenv import load_dotenv

from .models import FileInfo, FileOperation, OrganizationPlan


def build_prompt(files: list[FileInfo], base_path: Path) -> str:
    """Build a prompt for Claude to analyze files."""
    file_list = []
    for f in files:
        file_list.append(
            {
                "name": f.name,
                "type": f.display_type,
                "extension": f.extension,
                "size_bytes": f.size,
                "is_folder": f.is_directory,
                "is_app": f.is_app_bundle,
            }
        )

    return f"""Analyze these files from a desktop folder and create an organization plan.

FILES TO ORGANIZE:
{json.dumps(file_list, indent=2)}

INSTRUCTIONS:
1. Group related files into specific, descriptive folders that reflect the actual content.
   - BAD folder names: "Documents", "PDFs", "Files", "Misc", "Other"
   - GOOD folder names: "Resumes_and_CVs", "Lease_Agreements", "Immigration_Records", "Tax_Returns_2024", "Project_Mockups"
   Use names that tell you exactly what's inside at a glance. Be as specific as the files allow.
2. Do NOT move:
   - Applications (.app bundles)
   - Existing folders (unless they should be nested)
3. For each file move, provide a brief reason

Respond with ONLY valid JSON in this exact format:
{{
    "folders_to_create": ["Specific_Folder_Name1", "Specific_Folder_Name2"],
    "operations": [
        {{"source": "filename.ext", "destination": "Specific_Folder_Name/filename.ext", "reason": "brief reason"}}
    ],
    "skipped": [
        {{"file": "filename", "reason": "why skipped"}}
    ]
}}

Be concise with reasons. Create 3-6 folders maximum. Group similar files together."""


def analyze_files(files: list[FileInfo], base_path: Path) -> OrganizationPlan:
    """
    Send files to Claude API for organization analysis.

    Args:
        files: List of files to analyze
        base_path: Base directory path

    Returns:
        OrganizationPlan with folders to create and file operations
    """
    load_dotenv()
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError(
            "ANTHROPIC_API_KEY environment variable is required. "
            "Get your API key at https://console.anthropic.com/"
        )

    client = Anthropic(api_key=api_key)

    prompt = build_prompt(files, base_path)

    message = client.messages.create(
        model="claude-opus-4-20250514",
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}],
    )

    # Extract text response
    response_text = message.content[0].text

    # Parse JSON response
    try:
        # Handle potential markdown code blocks
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0]
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0]

        data = json.loads(response_text.strip())
    except json.JSONDecodeError as e:
        raise ValueError(f"Failed to parse Claude response as JSON: {e}")

    # Build OrganizationPlan
    plan = OrganizationPlan()

    # Parse folders to create
    for folder_name in data.get("folders_to_create", []):
        plan.folders_to_create.append(base_path / folder_name)

    # Parse operations
    for op in data.get("operations", []):
        source = base_path / op["source"]
        destination = base_path / op["destination"]
        reason = op.get("reason", "")

        # Ensure destination folder is in folders_to_create
        dest_folder = destination.parent
        if dest_folder != base_path and dest_folder not in plan.folders_to_create:
            plan.folders_to_create.append(dest_folder)

        plan.operations.append(
            FileOperation(source=source, destination=destination, reason=reason)
        )

    # Parse skipped files
    for skip in data.get("skipped", []):
        file_name = skip.get("file", "")
        reason = skip.get("reason", "")
        # Find the full path for the skipped file
        matching = [f for f in files if f.name == file_name]
        if matching:
            plan.skipped.append((matching[0].path, reason))
        else:
            plan.skipped.append((base_path / file_name, reason))

    return plan
