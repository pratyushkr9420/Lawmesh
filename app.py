import asyncio
from fastmcp import FastMCP
import uvicorn
import httpx
import os
from dotenv import load_dotenv
from typing import Optional

load_dotenv(override=True)

# creating the open_states_mcp instance
mcp = FastMCP("Lawmesh MCP Server")

@mcp.tool()
async def list_jurisdictions(
    classification: Optional[str] = None,
    include: Optional[str] = None,
    page: int = 1,
    per_page: int = 52
) -> dict:
    """
    Retrieve jurisdictions from the OpenStates API with optional filtering and pagination.
    
    This tool fetches a list of U.S. states, territories, and federal districts
    that have legislative data available in the OpenStates database. Use this tool when:
    - You need to know what jurisdictions are available for legislative queries
    - A user asks about which states/territories have data available
    - You need to validate a jurisdiction before making other OpenStates API calls
    - Building jurisdiction selection interfaces or menus
    - Filtering jurisdictions by type (state, municipality, etc.)
    - Getting additional metadata like organizations or legislative sessions
    
    The returned jurisdictions include all 50 U.S. states plus territories like
    Puerto Rico, Washington D.C., and municipal governments where legislative
    data is tracked.
    
    Args:
        classification (str, optional): Filter jurisdictions by type. 
                                      Common values: "state", "municipality", "country"
                                      Default: None (returns all classifications)
        include (str, optional): Comma-separated list of additional data to include.
                               Available options: "organizations", "legislative_sessions", "latest_runs"
                               Example: "organizations,legislative_sessions"
                               Default: None (basic jurisdiction data only)
        page (int, optional): Page number for pagination. Default: 1
        per_page (int, optional): Number of results per page (1-52). Default: 52
    
    Returns:
        dict: Response containing:
              - results: List of jurisdiction objects with metadata
              - pagination: Pagination information (total_items, page, per_page, max_page)
              Each jurisdiction includes: name, abbreviation, classification, 
              division_id, url, and optionally organizations/sessions if requested
              
    Raises:
        ValueError: If OPENSTATES_API_KEY is not configured or invalid parameters
        RuntimeError: For network timeouts, HTTP errors, or API response issues
        
    Example usage:
        - "What states have legislative data available?" (no parameters)
        - "Show me only state-level jurisdictions" (classification="state")
        - "Get jurisdictions with their legislative sessions" (include="legislative_sessions")
        - "Show me municipal governments" (classification="municipality")
    """
    api_key = os.getenv('OPENSTATES_API_KEY')
    if not api_key:
        raise ValueError("OPENSTATES_API_KEY not configured")
    
    # Validate parameters
    if per_page < 1 or per_page > 52:
        raise ValueError("per_page must be between 1 and 52")
    if page < 1:
        raise ValueError("page must be 1 or greater")
    
    # Build query parameters
    params = {
        'page': page,
        'per_page': per_page
    }
    
    if classification:
        params['classification'] = classification
    if include:
        params['include'] = include
    
    try:
        async with httpx.AsyncClient(timeout=50.0) as client:
            response = await client.get(
                'https://v3.openstates.org/jurisdictions',
                headers={'x-api-key': api_key},
                params=params
            )
            response.raise_for_status()
            data = response.json()
            
            if 'results' not in data:
                raise ValueError("Invalid response format: missing 'results' field")
                
            return data
            
    except httpx.TimeoutException:
        raise RuntimeError("Request timeout while fetching jurisdictions")
    except httpx.HTTPError as e:
        raise RuntimeError(f"HTTP error occurred: {e}")
    except ValueError as e:
        raise RuntimeError(f"JSON parsing error: {e}")
    except Exception as e:
        raise RuntimeError(f"Unexpected error: {e}")

@mcp.tool()
async def get_jurisdiction(jurisdiction: str, include: Optional[str] = None) -> dict:
    """
    Retrieve detailed metadata for a specific U.S. jurisdiction from the OpenStates API.
    
    This tool fetches comprehensive information about a specific state, territory, or 
    federal district's legislative structure and data availability. Use this tool when:
    - A user asks for details about a specific state's legislature
    - You need to understand the legislative structure of a jurisdiction
    - Validating jurisdiction parameters before making other API calls
    - Getting current session information for a state
    - Understanding what types of legislative data are available for a jurisdiction
    - Retrieving organization details or legislative session information
    
    The tool accepts jurisdiction identifiers in multiple formats:
    - State abbreviations (e.g., "ca", "ny", "tx")
    - Full state names (e.g., "california", "new-york", "texas") 
    - OpenStates jurisdiction IDs (e.g., "ocd-jurisdiction/country:us/state:ca")
    
    Args:
        jurisdiction (str): The jurisdiction identifier. Can be state abbreviation,
                          full name, or OpenStates jurisdiction ID. Case-insensitive.
                          Examples: "CA", "california", "new-york", "tx"
        include (str, optional): Comma-separated list of additional data to include.
                               Available options: "organizations", "legislative_sessions", "latest_runs"
                               Example: "organizations,legislative_sessions"
                               Default: None (basic jurisdiction data only)
    
    Returns:
        dict: Comprehensive jurisdiction metadata including:
              - id: OpenStates jurisdiction ID
              - name: Official jurisdiction name
              - classification: Type (state, municipality, country)
              - division_id: Geographic division identifier
              - url: Official government website
              - latest_bill_update: Timestamp of last bill data update
              - latest_people_update: Timestamp of last people data update
              
              If include parameter is used, additional nested objects:
              - organizations: Legislative body organizations (if requested)
              - legislative_sessions: Current and historical sessions (if requested)
              - latest_runs: Data collection run information (if requested)
              
    Raises:
        ValueError: If OPENSTATES_API_KEY is not configured
        RuntimeError: For network timeouts, HTTP errors, invalid jurisdiction,
                     or API response issues
        
    Example usage:
        - "Tell me about California's legislature" (basic info)
        - "Get Texas details with legislative sessions" (include="legislative_sessions")
        - "Show New York with organizations and sessions" (include="organizations,legislative_sessions")
        - "Get Puerto Rico with all available data" (include="organizations,legislative_sessions,latest_runs")
    """
    api_key = os.getenv('OPENSTATES_API_KEY')
    if not api_key:
        raise ValueError("OPENSTATES_API_KEY not configured")
    
    # Build query parameters
    params = {}
    if include:
        params['include'] = include
    
    try:
        async with httpx.AsyncClient(timeout=50.0) as client:
            response = await client.get(
                f'https://v3.openstates.org/jurisdictions/{jurisdiction}',
                headers={'x-api-key': api_key},
                params=params
            )
            response.raise_for_status()
            data = response.json()
            return data
    except httpx.TimeoutException:
        raise RuntimeError("Request timeout while fetching jurisdiction metadata")
    except httpx.HTTPError as e:
        raise RuntimeError(f"HTTP error occurred: {e}")
    except ValueError as e:
        raise RuntimeError(f"JSON parsing error: {e}")
    except Exception as e:
        raise RuntimeError(f"Unexpected error: {e}")

@mcp.tool()
async def get_people(
    jurisdiction: Optional[str] = None,
    name: Optional[str] = None,
    id: Optional[str] = None,
    org_classification: Optional[str] = None,
    district: Optional[str] = None,
    include: Optional[str] = None,
    page: int = 1,
    per_page: int = 10
) -> dict:
    """
    Search and retrieve people/legislators from the OpenStates API.
    
    This tool searches for current and former legislators, governors, and other
    government officials across U.S. jurisdictions. Use this tool when:
    - A user asks about specific politicians or legislators
    - You need to find representatives for a particular district
    - Looking up officials by name, role, or jurisdiction
    - Getting detailed biographical information about government officials
    - Finding legislators by their current position or committee memberships
    
    The search requires at least one filtering parameter (jurisdiction, name, or id)
    to prevent overly broad queries that could return thousands of results.
    
    Args:
        jurisdiction (str, optional): Filter by jurisdiction (state/territory).
                                    Examples: "ca", "california", "ny", "texas"
                                    Default: None
        name (str, optional): Filter by person's name (case-insensitive partial match).
                             Examples: "Smith", "John Doe", "Johnson"
                             Default: None
        id (str, optional): Filter by specific person ID(s). Can be comma-separated
                          for multiple IDs. Examples: "ocd-person/12345", "id1,id2"
                          Default: None
        org_classification (str, optional): Filter by current organizational role.
                                          Common values: "upper", "lower", "executive"
                                          Examples: "upper" (Senate), "lower" (House)
                                          Default: None
        district (str, optional): Filter by district name or number.
                                Examples: "1", "District 5", "At-Large"
                                Default: None
        include (str, optional): Comma-separated list of additional data to include.
                               Available options: "other_names", "other_identifiers", 
                               "links", "sources", "offices"
                               Example: "other_names,links,offices"
                               Default: None (basic person data only)
        page (int, optional): Page number for pagination. Default: 1
        per_page (int, optional): Results per page (1-100). Default: 10
    
    Returns:
        dict: Response containing:
              - results: List of Person objects with detailed information
              - pagination: Pagination metadata (total_items, page, per_page, max_page)
              
              Each Person object includes:
              - id: OpenStates person ID
              - name: Full name
              - party: Political party affiliation
              - current_role: Current position/office
              - jurisdiction: Associated jurisdiction
              - birth_date: Date of birth (if available)
              - email: Contact email (if available)
              - image: Photo URL (if available)
              
              If include parameter is used, additional data:
              - other_names: Alternative names/nicknames
              - other_identifiers: External IDs (social media, etc.)
              - links: Related websites and profiles
              - sources: Data source information
              - offices: Contact office information
              
    Raises:
        ValueError: If OPENSTATES_API_KEY is not configured or no search parameters provided
        RuntimeError: For network timeouts, HTTP errors, or API response issues
        
    Example usage:
        - "Find legislators in California" (jurisdiction="ca")
        - "Search for John Smith" (name="John Smith")
        - "Get Texas Senate members" (jurisdiction="tx", org_classification="upper")
        - "Find representative for District 5 in New York" (jurisdiction="ny", district="5")
        - "Get detailed info for specific person" (id="ocd-person/12345", include="links,offices")
    """
    api_key = os.getenv('OPENSTATES_API_KEY')
    if not api_key:
        raise ValueError("OPENSTATES_API_KEY not configured")
    
    # Validate that at least one search parameter is provided
    search_params = [jurisdiction, name, id]
    if not any(search_params):
        raise ValueError("At least one search parameter (jurisdiction, name, or id) must be provided")
    
    # Validate pagination parameters
    if per_page < 1 or per_page > 100:
        raise ValueError("per_page must be between 1 and 100")
    if page < 1:
        raise ValueError("page must be 1 or greater")
    
    # Build query parameters
    params = {
        'page': page,
        'per_page': per_page
    }
    
    if jurisdiction:
        params['jurisdiction'] = jurisdiction
    if name:
        params['name'] = name
    if id:
        params['id'] = id
    if org_classification:
        params['org_classification'] = org_classification
    if district:
        params['district'] = district
    if include:
        params['include'] = include
    
    try:
        async with httpx.AsyncClient(timeout=50.0) as client:
            response = await client.get(
                'https://v3.openstates.org/people',
                headers={'x-api-key': api_key},
                params=params
            )
            response.raise_for_status()
            data = response.json()
            
            if 'results' not in data:
                raise ValueError("Invalid response format: missing 'results' field")
                
            return data
            
    except httpx.TimeoutException:
        raise RuntimeError("Request timeout while fetching people data")
    except httpx.HTTPError as e:
        raise RuntimeError(f"HTTP error occurred: {e}")
    except ValueError as e:
        raise RuntimeError(f"JSON parsing error: {e}")
    except Exception as e:
        raise RuntimeError(f"Unexpected error: {e}")

@mcp.tool()
async def get_bills(
    jurisdiction: Optional[str] = None,
    session: Optional[str] = None,
    chamber: Optional[str] = None,
    identifier: Optional[str] = None,
    classification: Optional[str] = None,
    subject: Optional[str] = None,
    updated_since: Optional[str] = None,
    created_since: Optional[str] = None,
    action_since: Optional[str] = None,
    sponsor: Optional[str] = None,
    sponsor_classification: Optional[str] = None,
    q: Optional[str] = None,
    include: Optional[str] = None,
    sort: Optional[str] = None,
    page: int = 1,
    per_page: int = 10
) -> dict:
    """
    Search and retrieve legislative bills from the OpenStates API.
    
    This tool searches for current and historical legislative bills, resolutions, and
    other legislative documents across U.S. jurisdictions. Use this tool when:
    - A user asks about specific bills or legislation
    - You need to find bills by topic, sponsor, or other criteria
    - Looking up bill status, voting records, or legislative history
    - Searching for bills in a specific session or chamber
    - Getting detailed bill text, amendments, or related documents
    - Tracking legislative activity over time
    
    The search requires at least one filtering parameter to prevent overly broad queries.
    
    Args:
        jurisdiction (str, optional): Filter by jurisdiction (state/territory).
                                    Examples: "ca", "california", "ny", "texas"
                                    Default: None
        session (str, optional): Filter by legislative session identifier.
                               Examples: "2023", "2022-2023", "2023 Regular Session"
                               Default: None
        chamber (str, optional): Filter by chamber of origination.
                               Common values: "upper" (Senate), "lower" (House), "legislature"
                               Default: None
        identifier (str, optional): Filter by specific bill identifier(s).
                                  Examples: "HB 123", "SB 456", "AB123,SB456" (comma-separated)
                                  Default: None
        classification (str, optional): Filter by bill type.
                                      Common values: "bill", "resolution", "constitutional amendment"
                                      Default: None
        subject (str, optional): Filter by bill subject/topic.
                               Examples: "education", "healthcare", "taxes"
                               Default: None
        updated_since (str, optional): Filter bills updated after date (ISO format).
                                     Example: "2023-01-01" or "2023-01-01T00:00:00"
                                     Default: None
        created_since (str, optional): Filter bills created after date (ISO format).
                                     Example: "2023-01-01" or "2023-01-01T00:00:00"
                                     Default: None
        action_since (str, optional): Filter bills with actions after date (ISO format).
                                    Example: "2023-01-01" or "2023-01-01T00:00:00"
                                    Default: None
        sponsor (str, optional): Filter by sponsor name or ID.
                               Examples: "John Smith", "ocd-person/12345"
                               Default: None
        sponsor_classification (str, optional): Filter by sponsorship type.
                                              Common values: "primary", "cosponsor"
                                              Default: None
        q (str, optional): Full text search term for bill content.
                         Examples: "climate change", "tax reform", "education funding"
                         Default: None
        include (str, optional): Comma-separated list of additional data to include.
                               Available options: "sponsorships", "abstracts", "other_titles",
                               "other_identifiers", "actions", "sources", "documents", 
                               "versions", "votes", "related_bills"
                               Example: "sponsorships,actions,votes"
                               Default: None (basic bill data only)
        sort (str, optional): Sort order for results.
                            Options: "updated_asc", "updated_desc", "first_action_asc",
                            "first_action_desc", "latest_action_asc", "latest_action_desc"
                            Default: "updated_desc"
        page (int, optional): Page number for pagination. Default: 1
        per_page (int, optional): Results per page (1-100). Default: 10
    
    Returns:
        dict: Response containing:
              - results: List of Bill objects with detailed legislative information
              - pagination: Pagination metadata (total_items, page, per_page, max_page)
              
              Each Bill object includes:
              - id: OpenStates bill ID
              - identifier: Bill number (e.g., "HB 123")
              - title: Bill title/summary
              - classification: Bill type (bill, resolution, etc.)
              - session: Legislative session
              - jurisdiction: Associated jurisdiction
              - chamber: Chamber of origination
              - created_at: Bill creation date
              - updated_at: Last update timestamp
              - latest_action_date: Most recent action date
              - latest_action_description: Description of latest action
              
              If include parameter is used, additional data:
              - sponsorships: Bill sponsors and co-sponsors
              - actions: Complete legislative history and actions
              - votes: Voting records and results
              - documents: Related documents and attachments
              - versions: Different versions of bill text
              - abstracts: Bill summaries and abstracts
              
    Raises:
        ValueError: If OPENSTATES_API_KEY is not configured or no search parameters provided
        RuntimeError: For network timeouts, HTTP errors, or API response issues
        
    Example usage:
        - "Find bills in California" (jurisdiction="ca")
        - "Search for education bills" (subject="education" or q="education")
        - "Get House bills from 2023 session" (chamber="lower", session="2023")
        - "Find bills by John Smith" (sponsor="John Smith")
        - "Get bill HB 123 with full details" (identifier="HB 123", include="sponsorships,actions,votes")
        - "Search recent tax legislation" (q="tax", updated_since="2023-01-01")
    """
    api_key = os.getenv('OPENSTATES_API_KEY')
    if not api_key:
        raise ValueError("OPENSTATES_API_KEY not configured")
    
    # Validate that at least one search parameter is provided
    search_params = [jurisdiction, session, chamber, identifier, classification, 
                    subject, updated_since, created_since, action_since, sponsor, 
                    sponsor_classification, q]
    if not any(search_params):
        raise ValueError("At least one search parameter must be provided to filter results")
    
    # Validate pagination parameters
    if per_page < 1 or per_page > 100:
        raise ValueError("per_page must be between 1 and 100")
    if page < 1:
        raise ValueError("page must be 1 or greater")
    
    # Build query parameters
    params = {
        'page': page,
        'per_page': per_page
    }
    
    if jurisdiction:
        params['jurisdiction'] = jurisdiction
    if session:
        params['session'] = session
    if chamber:
        params['chamber'] = chamber
    if identifier:
        params['identifier'] = identifier
    if classification:
        params['classification'] = classification
    if subject:
        params['subject'] = subject
    if updated_since:
        params['updated_since'] = updated_since
    if created_since:
        params['created_since'] = created_since
    if action_since:
        params['action_since'] = action_since
    if sponsor:
        params['sponsor'] = sponsor
    if sponsor_classification:
        params['sponsor_classification'] = sponsor_classification
    if q:
        params['q'] = q
    if include:
        params['include'] = include
    if sort:
        params['sort'] = sort
    
    try:
        async with httpx.AsyncClient(timeout=50.0) as client:
            response = await client.get(
                'https://v3.openstates.org/bills',
                headers={'x-api-key': api_key},
                params=params
            )
            response.raise_for_status()
            data = response.json()
            
            if 'results' not in data:
                raise ValueError("Invalid response format: missing 'results' field")
                
            return data
            
    except httpx.TimeoutException:
        raise RuntimeError("Request timeout while fetching bills data")
    except httpx.HTTPError as e:
        raise RuntimeError(f"HTTP error occurred: {e}")
    except ValueError as e:
        raise RuntimeError(f"JSON parsing error: {e}")
    except Exception as e:
        raise RuntimeError(f"Unexpected error: {e}")

app = mcp.http_app()

if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=7860, log_level="info")

