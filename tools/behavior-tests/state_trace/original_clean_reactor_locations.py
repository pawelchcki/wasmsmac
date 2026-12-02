"""Index the observed controls in the original Clean Reactor draft rehearsal."""

import json
from pathlib import Path

from state_trace.garden_riot_locations import EXECUTABLE
from state_trace.original_route_locations import same_year_view_locations


SOURCE = Path('state_trace/recovered-campaign-observations/citizen-gaian-my3401-clean-reactor.json')


def clean_reactor_workshop_locations(directory, kinds=('rectangle',)):
    path = directory / SOURCE
    if not path.is_file():
        return
    document = json.loads(path.read_bytes())
    viewport = document['viewport']
    if (document['schema_version'], document['original_executable_sha256'], viewport) != (1, EXECUTABLE, [1024, 768]):
        raise ValueError('Unsupported original Clean Reactor Workshop location schema')
    metadata = dict(source=SOURCE.as_posix(), edition='alien-crossfire', executable_sha256=EXECUTABLE,
                    case=SOURCE.stem, observation_mode='original same-year Workshop replay')
    key = 'same_year_clean_reactor'
    yield from same_year_view_locations(document[key], key, document['original_actions'], metadata, kinds, viewport)
