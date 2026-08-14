Services:
    api-gateway: Single entry point, routing, auth verification, rate limiting
    auth service
    user service
    rider service- Rider profiles, ride requests
    payment service - Fare calculation, mock payment processing, idempotent charge handling
    driver service - Driver profiles, live location updates
    matching service - Matches ride request → nearest available driver
    trip service - Trip lifecycle (requested → accepted → in-progress → completed) — the saga orchestrator

Database per service
Redis for geospatial queries + caching 
