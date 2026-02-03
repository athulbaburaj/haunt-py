# GRID Esports API Documentation

This document contains notes on the GRID API structure for Valorant esports data.

## API Endpoints

### 1. Central Data API (Metadata)
**URL:** `https://api-op.grid.gg/central-data/graphql`

Used for querying metadata like teams, tournaments, and series lists.

### 2. Series State API (Live Data Feed)
**URL:** `https://api-op.grid.gg/live-data-feed/series-state/graphql`

Used for querying detailed match/series data including player stats, maps, and game details.

## Authentication

All requests require the `x-api-key` header:
```
x-api-key: YOUR_GRID_API_KEY
```

## Key Values

| Item | Value |
|------|-------|
| Valorant Title ID | `6` |

## GraphQL Queries

### Get Team ID
```graphql
query GetTeams($name: String!) {
  teams(filter: { titleId: 6, name: { contains: $name } }, first: 5) {
    edges {
      node {
        id
        name
        logoUrl
      }
    }
  }
}
```

### Get Team Series
```graphql
query GetTeamSeries($teamId: ID!, $limit: Int!) {
  allSeries(
    filter: { teamIds: [$teamId], titleId: 6 }
    orderBy: StartTimeScheduled
    orderDirection: DESC
    first: $limit
  ) {
    edges {
      node {
        id
        startTimeScheduled
        tournament { name }
        teams { 
          baseInfo { name }
        }
      }
    }
  }
}
```

### Get Series Details (with Player/Agent Data)
```graphql
query GetSeriesState($id: ID!) {
  seriesState(id: $id) {
    id
    started
    finished
    teams {
      name
      score
      players {
        name
        kills
        deaths
        killAssistsReceived
      }
    }
    games {
      sequenceNumber
      map { name }
      teams {
        name
        score
        won
        players {
          name
          character { id name }
          kills
          deaths
          killAssistsReceived
        }
      }
    }
  }
}
```

## Data Structure Hierarchy

```
seriesState
├── id, started, finished
├── teams[] (series-level aggregate)
│   ├── name, score
│   └── players[] (series-level stats, NO agent)
│       ├── name
│       ├── kills, deaths, killAssistsReceived
│       └── (NO character field at this level)
└── games[] (per-map data)
    ├── sequenceNumber
    ├── map { name }
    └── teams[]
        ├── name, score, won
        └── players[] (game-level stats, HAS agent)
            ├── name
            ├── character { id, name }  ← AGENT DATA HERE
            ├── kills, deaths, killAssistsReceived
            └── roles[]
```

## Important Notes

1. **Agent/Character data is ONLY available at game level**, not series level
   - Path: `seriesState.games[].teams[].players[].character`

2. **Agent names from API are lowercase** (e.g., "sova", "jett", "omen")
   - Need case-insensitive matching when comparing to role mappings

3. **The `segments` field was removed** from our queries as it caused `FIELD_NOT_FOUND` errors
   - Round-by-round data may require different query structure

4. **Team filtering uses `teamIds` array**, not singular `teamId`

5. **Ordering parameters:**
   - `orderBy: StartTimeScheduled` (enum, not string)
   - `orderDirection: DESC` or `ASC`

## GamePlayerState Fields (from API docs)

| Field | Type | Description |
|-------|------|-------------|
| id | ID! | GRID ID of this Player |
| name | String! | Name of this Player |
| character | Character | In-game character (agent) for this Game |
| roles | [PlayerRole!]! | Roles this Player has in this Game |
| participationStatus | ParticipationStatus! | Indicates participation status |
| kills | Int! | Number of enemy kills |
| deaths | - | (available via killAssistsReceived pattern) |
| killAssistsReceived | Int! | Number of assists received |
| money | Int! | Amount of money held |
| loadoutValue | Int! | Total value of loadout |
| netWorth | Int! | Sum of money and inventory |

## Official Documentation

- API Reference: https://portal.grid.gg/documentation/api-reference/live-data-feed/api-reference-series-state-api
