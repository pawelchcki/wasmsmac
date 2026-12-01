"""Project and validate the owner-sealed original Crossfire T980–T990 continuation."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import native_tile, read, row, state_reference
from state_trace.post_retirement_t710_extract import SESSION_SHA
from state_trace.post_retirement_t770_extract import validate_research_point
from state_trace.post_retirement_t840_extract import frame_name, queue_fields, source_stem
from state_trace.post_retirement_t850_extract import dust_fields
from state_trace.post_retirement_t890_extract import normalize_action, reject_glyph_matrices
from state_trace.post_retirement_t940_extract import energies, native_city
from state_trace.post_retirement_t960_extract import validate_intakes

from state_trace.post_retirement_t970_extract import notice_paint

from state_trace.post_retirement_t980_extract import source_label_year, validate_workers

MANIFEST_SHA = 'c54f0caac3397940231dbf5106fbd5bb8ec8ebd232ec1f43cba7a33ba5473dfb'
FOLLOW_ON_SHA = '5a59acad4e61cddccf5c8c854430bfdd8a9c7c41c52fbc6b3a344adb03b52527'
TAR_SHA = '4dfd42ca7271c51e226edea2d06c9ea9dc975335a1d034bc2c1245e48c399024'
HERCULES_AUDIT = 'campaign-my3090-original-hercules-perihelion-lifecycle-t990-audit.private.json'
HERCULES_AUDIT_SHA = '86c6ce6bd3b473d96592bf62f0e88100e6b47763b334d0dd7612d47ef9805be7'
MARKET_AUDIT = 'campaign-my3091-hive-market-original-t990-audit.private.json'
MARKET_AUDIT_SHA = '6577fdfc108805cc7d40428c2cc95e0a3408f14bdd2b281b76cd7f019f47938e'
FACILITIES = 'campaign-my3091-original-gaian-t990-facility-and-market-flow.private.json'
FACILITIES_SHA = 'e9a92b0a0f5df362ceafd4b8c748dc4ebb4b27a9a20e8fe243b0d4962f176ab0'
NAMED = {'campaign-my3081-t980-verified-map': (981, 0, 40, 571),
 'campaign-my3082-gaian-children-riots-proceed-selected-t990': (982, 1, 40, 573),
 'campaign-my3082-gaian-children-riots-t990': (982, 1, 40, 573),
 'campaign-my3082-hive-market-initiative-notice-t990': (981, 1, 40, 572),
 'campaign-my3082-hive-orbital-fecundity-tower-nessus-t990': (981, 1, 40, 572),
 'campaign-my3082-hive-orbital-morgan-collections-hydroponics-t990': (981, 1, 40, 572),
 'campaign-my3082-hive-orbital-new-jerusalem-power-t990': (981, 1, 40, 571),
 'campaign-my3082-hive-orbital-paradise-swarming-nessus-t990': (981, 1, 40, 572),
 'campaign-my3082-hive-orbital-society-grid-food-event-3330-t970': (981, 1, 40, 572),
 'campaign-my3082-hive-orbital-the-colony-geosync-t990': (981, 1, 40, 572),
 'campaign-my3082-hive-orbital-uhq-hydroponics-paused-t990': (981, 1, 40, 571),
 'campaign-my3083-gaian-children-riots-proceed-selected-t990': (983, 1, 40, 573),
 'campaign-my3083-gaian-children-riots-t990': (983, 1, 40, 573),
 'campaign-my3083-hive-market-initiative-notice-t990': (982, 1, 40, 574),
 'campaign-my3083-hive-orbital-deep-passages-geosync-t990': (982, 1, 40, 574),
 'campaign-my3083-hive-orbital-fecundity-tower-nessus-t990': (982, 1, 40, 574),
 'campaign-my3083-hive-orbital-morgan-collections-hydroponics-t990': (982, 1, 40, 573),
 'campaign-my3083-hive-orbital-new-jerusalem-power-t990': (982, 1, 40, 573),
 'campaign-my3083-hive-orbital-paradise-swarming-nessus-t990': (982, 1, 40, 574),
 'campaign-my3083-hive-orbital-society-grid-food-event-3348-t970': (982, 1, 40, 574),
 'campaign-my3083-hive-orbital-uhq-hydroponics-t990': (982, 1, 40, 573),
 'campaign-my3084-gaian-children-riots-proceed-selected-t990': (984, 1, 40, 575),
 'campaign-my3084-gaian-children-riots-t990': (984, 1, 40, 575),
 'campaign-my3084-hive-market-initiative-notice-t990': (983, 1, 40, 577),
 'campaign-my3084-hive-orbital-buran-prospect-geosync-t990': (983, 1, 40, 574),
 'campaign-my3084-hive-orbital-fecundity-tower-power-t990': (983, 1, 40, 577),
 'campaign-my3084-hive-orbital-morgan-collections-nessus-t990': (983, 1, 40, 574),
 'campaign-my3084-hive-orbital-new-jerusalem-power-t990': (983, 1, 40, 573),
 'campaign-my3084-hive-orbital-paradise-swarming-nessus-t990': (983, 1, 40, 577),
 'campaign-my3084-hive-orbital-society-grid-food-event-3372-t970': (983, 1, 40, 577),
 'campaign-my3084-hive-orbital-the-hive-geosync-t990': (983, 1, 40, 573),
 'campaign-my3084-hive-orbital-uhq-hydroponics-t990': (983, 1, 40, 573),
 'campaign-my3085-gaian-children-riots-proceed-selected-t990': (985, 1, 40, 577),
 'campaign-my3085-gaian-children-riots-t990': (985, 1, 40, 577),
 'campaign-my3085-hive-market-initiative-notice-t990': (984, 1, 40, 578),
 'campaign-my3085-hive-orbital-fecundity-tower-power-t990': (984, 1, 40, 578),
 'campaign-my3085-hive-orbital-house-of-martyrs-geosync-t990': (984, 1, 40, 576),
 'campaign-my3085-hive-orbital-labor-network-geosync-t990': (984, 1, 40, 578),
 'campaign-my3085-hive-orbital-morgan-collections-nessus-t990': (984, 1, 40, 576),
 'campaign-my3085-hive-orbital-paradise-swarming-power-t990': (984, 1, 40, 578),
 'campaign-my3085-hive-orbital-social-engineering-den-geosync-t990': (984, 1, 40, 578),
 'campaign-my3085-hive-orbital-society-grid-food-event-3396-t970': (984, 1, 40, 578),
 'campaign-my3085-hive-orbital-the-hive-nessus-t990': (984, 1, 40, 575),
 'campaign-my3085-hive-orbital-uhq-hydroponics-t990': (984, 1, 40, 575),
 'campaign-my3086-gaian-children-riots-proceed-selected-t990': (986, 1, 40, 580),
 'campaign-my3086-gaian-children-riots-t990': (986, 1, 40, 580),
 'campaign-my3086-hive-market-initiative-notice-t990': (985, 1, 40, 580),
 'campaign-my3086-hive-orbital-morgan-collections-nessus-t990': (985, 1, 40, 579),
 'campaign-my3086-hive-orbital-paradise-swarming-power-t990': (985, 1, 40, 580),
 'campaign-my3086-hive-orbital-peoples-endeavor-geosync-t990': (985, 1, 40, 580),
 'campaign-my3086-hive-orbital-society-grid-food-event-3414-t970': (985, 1, 40, 580),
 'campaign-my3086-hive-orbital-the-hive-power-t990': (985, 1, 40, 577),
 'campaign-my3086-hive-orbital-uhq-nessus-t990': (985, 1, 40, 577),
 'campaign-my3087-gaian-children-riots-proceed-selected-t990': (987, 1, 40, 583),
 'campaign-my3087-gaian-children-riots-t990': (987, 1, 40, 583),
 'campaign-my3087-hive-market-initiative-notice-t990': (986, 1, 40, 583),
 'campaign-my3087-hive-orbital-bunker-118-geosync-t990': (986, 1, 40, 582),
 'campaign-my3087-hive-orbital-morgan-collections-power-t990': (986, 1, 40, 582),
 'campaign-my3087-hive-orbital-society-grid-food-event-3434-t970': (986, 1, 40, 583),
 'campaign-my3087-hive-orbital-sparta-command-geosync-t990': (986, 1, 40, 580),
 'campaign-my3087-hive-orbital-the-hive-power-t990': (986, 1, 40, 580),
 'campaign-my3087-hive-orbital-uhq-nessus-t990': (986, 1, 40, 580),
 'campaign-my3088-gaian-children-riots-proceed-selected-t990': (988, 1, 40, 582),
 'campaign-my3088-gaian-children-riots-t990': (988, 1, 40, 582),
 'campaign-my3088-hive-market-initiative-notice-t990': (987, 1, 40, 585),
 'campaign-my3088-hive-orbital-society-grid-food-event-3446-t970': (987, 1, 40, 585),
 'campaign-my3088-hive-orbital-uhq-nessus-t990': (987, 1, 40, 583),
 'campaign-my3088-hive-orbital-unification-cavern-geosync-t990': (987, 1, 40, 585),
 'campaign-my3089-gaian-children-riots-proceed-selected-t990': (989, 1, 40, 586),
 'campaign-my3089-gaian-children-riots-t990': (989, 1, 40, 586),
 'campaign-my3089-hive-market-initiative-notice-t990': (988, 1, 40, 586),
 'campaign-my3089-hive-orbital-morgan-collections-power-t990': (988, 1, 40, 586),
 'campaign-my3089-hive-orbital-society-grid-nessus-t990': (988, 1, 40, 586),
 'campaign-my3089-hive-orbital-uhq-nessus-t990': (988, 1, 40, 584),
 'campaign-my3090-gaian-children-riots-proceed-selected-t990': (990, 1, 40, 589),
 'campaign-my3090-gaian-children-riots-t990': (990, 1, 40, 589),
 'campaign-my3090-hive-market-initiative-notice-t990': (989, 1, 40, 589),
 'campaign-my3090-hive-orbital-factory-maze-geosync-t990': (989, 1, 40, 589),
 'campaign-my3090-hive-orbital-society-grid-nessus-t990': (989, 1, 40, 589),
 'campaign-my3090-hive-orbital-uhq-nessus-t990': (989, 1, 40, 587),
 'campaign-my3090-original-hercules-perihelion-recession-t990': (990, 1, 40, 591),
 'campaign-my3091-gaian-children-riots-proceed-selected-t990': (991, 1, 40, 593),
 'campaign-my3091-gaian-children-riots-t990': (991, 1, 40, 593),
 'campaign-my3091-hive-market-initiative-notice-t990': (990, 1, 40, 593),
 'campaign-my3091-hive-orbital-hole-of-aspiration-geosync-t990': (990, 1, 40, 593),
 'campaign-my3091-hive-orbital-society-grid-nessus-t990': (990, 1, 40, 593),
 'campaign-my3091-hive-orbital-uhq-power-event-3482-t970': (990, 1, 40, 591),
 'campaign-my3091-t990-verified-map': (991, 0, 40, 593)}
SETTLED_COUNTS = ((40, 571),
 (40, 573),
 (40, 573),
 (40, 575),
 (40, 577),
 (40, 580),
 (40, 583),
 (40, 582),
 (40, 586),
 (40, 589),
 (40, 593))
INPUTS = [{'index': 3319, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3081},
 {'index': 3321, 'action': 'click', 'point': [511, 432], 'native_year': 3081},
 {'index': 3323, 'action': 'click', 'point': [511, 432], 'native_year': 3081},
 {'index': 3325, 'action': 'click', 'point': [511, 432], 'native_year': 3081},
 {'index': 3327, 'action': 'click', 'point': [511, 432], 'native_year': 3081},
 {'index': 3329, 'action': 'click', 'point': [511, 432], 'native_year': 3081},
 {'index': 3330, 'action': 'click', 'point': [511, 432], 'native_year': 3081},
 {'index': 3332, 'action': 'click', 'point': [511, 432], 'native_year': 3081},
 {'index': 3334, 'action': 'click', 'point': [511, 432], 'native_year': 3082},
 {'index': 3336, 'action': 'click', 'point': [511, 452], 'native_year': 3082},
 {'index': 3337, 'action': 'click', 'point': [675, 482], 'native_year': 3082},
 {'index': 3339, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3082},
 {'index': 3341, 'action': 'click', 'point': [511, 432], 'native_year': 3082},
 {'index': 3343, 'action': 'click', 'point': [511, 432], 'native_year': 3082},
 {'index': 3345, 'action': 'click', 'point': [511, 432], 'native_year': 3082},
 {'index': 3347, 'action': 'click', 'point': [511, 432], 'native_year': 3082},
 {'index': 3348, 'action': 'click', 'point': [511, 432], 'native_year': 3082},
 {'index': 3350, 'action': 'click', 'point': [511, 432], 'native_year': 3082},
 {'index': 3352, 'action': 'click', 'point': [511, 432], 'native_year': 3082},
 {'index': 3354, 'action': 'click', 'point': [511, 432], 'native_year': 3083},
 {'index': 3356, 'action': 'click', 'point': [511, 452], 'native_year': 3083},
 {'index': 3357, 'action': 'click', 'point': [675, 482], 'native_year': 3083},
 {'index': 3359, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3083},
 {'index': 3361, 'action': 'click', 'point': [511, 432], 'native_year': 3083},
 {'index': 3363, 'action': 'click', 'point': [511, 432], 'native_year': 3083},
 {'index': 3365, 'action': 'click', 'point': [511, 432], 'native_year': 3083},
 {'index': 3367, 'action': 'click', 'point': [511, 432], 'native_year': 3083},
 {'index': 3369, 'action': 'click', 'point': [511, 432], 'native_year': 3083},
 {'index': 3371, 'action': 'click', 'point': [511, 432], 'native_year': 3083},
 {'index': 3372, 'action': 'click', 'point': [511, 432], 'native_year': 3083},
 {'index': 3374, 'action': 'click', 'point': [511, 432], 'native_year': 3083},
 {'index': 3376, 'action': 'click', 'point': [511, 432], 'native_year': 3084},
 {'index': 3378, 'action': 'click', 'point': [511, 452], 'native_year': 3084},
 {'index': 3379, 'action': 'click', 'point': [675, 482], 'native_year': 3084},
 {'index': 3381, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3084},
 {'index': 3383, 'action': 'click', 'point': [511, 432], 'native_year': 3084},
 {'index': 3385, 'action': 'click', 'point': [511, 432], 'native_year': 3084},
 {'index': 3387, 'action': 'click', 'point': [511, 432], 'native_year': 3084},
 {'index': 3389, 'action': 'click', 'point': [511, 432], 'native_year': 3084},
 {'index': 3391, 'action': 'click', 'point': [511, 432], 'native_year': 3084},
 {'index': 3393, 'action': 'click', 'point': [511, 432], 'native_year': 3084},
 {'index': 3395, 'action': 'click', 'point': [511, 432], 'native_year': 3084},
 {'index': 3396, 'action': 'click', 'point': [511, 432], 'native_year': 3084},
 {'index': 3398, 'action': 'click', 'point': [511, 432], 'native_year': 3084},
 {'index': 3400, 'action': 'click', 'point': [511, 432], 'native_year': 3085},
 {'index': 3402, 'action': 'click', 'point': [511, 452], 'native_year': 3085},
 {'index': 3403, 'action': 'click', 'point': [675, 482], 'native_year': 3085},
 {'index': 3405, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3085},
 {'index': 3407, 'action': 'click', 'point': [511, 432], 'native_year': 3085},
 {'index': 3409, 'action': 'click', 'point': [511, 432], 'native_year': 3085},
 {'index': 3411, 'action': 'click', 'point': [511, 432], 'native_year': 3085},
 {'index': 3413, 'action': 'click', 'point': [511, 432], 'native_year': 3085},
 {'index': 3414, 'action': 'click', 'point': [511, 432], 'native_year': 3085},
 {'index': 3416, 'action': 'click', 'point': [511, 432], 'native_year': 3085},
 {'index': 3418, 'action': 'click', 'point': [511, 432], 'native_year': 3086},
 {'index': 3420, 'action': 'click', 'point': [511, 452], 'native_year': 3086},
 {'index': 3421, 'action': 'click', 'point': [675, 482], 'native_year': 3086},
 {'index': 3423, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3086},
 {'index': 3425, 'action': 'click', 'point': [511, 432], 'native_year': 3086},
 {'index': 3427, 'action': 'click', 'point': [511, 432], 'native_year': 3086},
 {'index': 3429, 'action': 'click', 'point': [511, 432], 'native_year': 3086},
 {'index': 3431, 'action': 'click', 'point': [511, 432], 'native_year': 3086},
 {'index': 3433, 'action': 'click', 'point': [511, 432], 'native_year': 3086},
 {'index': 3434, 'action': 'click', 'point': [511, 432], 'native_year': 3086},
 {'index': 3436, 'action': 'click', 'point': [511, 432], 'native_year': 3087},
 {'index': 3438, 'action': 'click', 'point': [511, 452], 'native_year': 3087},
 {'index': 3439, 'action': 'click', 'point': [675, 482], 'native_year': 3087},
 {'index': 3441, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3087},
 {'index': 3443, 'action': 'click', 'point': [511, 432], 'native_year': 3087},
 {'index': 3445, 'action': 'click', 'point': [511, 432], 'native_year': 3087},
 {'index': 3446, 'action': 'click', 'point': [511, 432], 'native_year': 3087},
 {'index': 3448, 'action': 'click', 'point': [511, 432], 'native_year': 3088},
 {'index': 3450, 'action': 'click', 'point': [511, 452], 'native_year': 3088},
 {'index': 3451, 'action': 'click', 'point': [675, 482], 'native_year': 3088},
 {'index': 3453, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3088},
 {'index': 3455, 'action': 'click', 'point': [511, 432], 'native_year': 3088},
 {'index': 3457, 'action': 'click', 'point': [511, 432], 'native_year': 3088},
 {'index': 3459, 'action': 'click', 'point': [511, 432], 'native_year': 3088},
 {'index': 3461, 'action': 'click', 'point': [511, 432], 'native_year': 3089},
 {'index': 3463, 'action': 'click', 'point': [511, 452], 'native_year': 3089},
 {'index': 3464, 'action': 'click', 'point': [675, 482], 'native_year': 3089},
 {'index': 3466, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3089},
 {'index': 3468, 'action': 'click', 'point': [511, 432], 'native_year': 3089},
 {'index': 3470, 'action': 'click', 'point': [511, 432], 'native_year': 3089},
 {'index': 3472, 'action': 'click', 'point': [511, 432], 'native_year': 3089},
 {'index': 3474, 'action': 'click', 'point': [511, 432], 'native_year': 3090},
 {'index': 3476, 'action': 'click', 'point': [511, 432], 'native_year': 3090},
 {'index': 3478, 'action': 'click', 'point': [511, 452], 'native_year': 3090},
 {'index': 3479, 'action': 'click', 'point': [675, 482], 'native_year': 3090},
 {'index': 3481, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3090},
 {'index': 3482, 'action': 'click', 'point': [511, 432], 'native_year': 3090},
 {'index': 3484, 'action': 'click', 'point': [511, 432], 'native_year': 3090},
 {'index': 3486, 'action': 'click', 'point': [511, 432], 'native_year': 3090},
 {'index': 3488, 'action': 'click', 'point': [511, 432], 'native_year': 3091},
 {'index': 3490, 'action': 'click', 'point': [511, 452], 'native_year': 3091},
 {'index': 3491, 'action': 'click', 'point': [675, 482], 'native_year': 3091}]
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = ((980, 981, 3081, 257696, '811f2dda21e1a34015d33cb79517dbf749af77fa8fcd99d721cf3695f9c87002'),
 (990, 991, 3091, 258840, '4a50dca36a388d4f5d3cda3632533e785a7f7f657d1f4d6a9d8c0fc04ca73a30'))
SAVE_HASHES = {980: '5dc23de5c756505df00466aa233f22b34f611cc0a8396d328451bfe2f025ad19',
 990: '7e847c450605ea161fb61d7699212a990ddd065e5f0e02ffc4daf1567940abb9'}
TERMINAL_HASH = 'ae85bacf6a5eff1571765278c6fe829294b35a79c8d972c8947a97c8469d8dcd'
LABELS = {'15': 'Nanometallurgy', '88': 'Transcendent Thought'}
LABS = (((15, 63), (88, 3236)),
 ((15, 73), (88, 2952)),
 ((15, 83), (88, 2875)),
 ((15, 93), (88, 2970)),
 ((15, 103), (88, 3183)),
 ((15, 113), (88, 3379)),
 ((15, 123), (88, 3675)),
 ((15, 133), (88, 3939)),
 ((15, 143), (88, 4184)),
 ((15, 154), (88, 4545)),
 ((15, 165), (88, 4776)))
MARKET_ACKS = (3334, 3354, 3376, 3400, 3418, 3436, 3448, 3461, 3474, 3488)
MARKET_TREASURIES = (2392, 2768, 1709, 2589, 3463, 4016, 5548, 7190, 7824, 8820)
MARKET_SETTLED_VALUES = ((1000, 1000, 2199),
 (1001, 1000, 2392),
 (1002, 1000, 692),
 (1003, 1000, 1709),
 (1004, 1000, 2589),
 (1005, 1000, 3463),
 (1006, 1000, 4016),
 (1007, 1000, 5758),
 (1008, 1000, 7190),
 (1009, 1000, 7824),
 (1010, 1000, 8820))
HISTORICAL_ORBITAL = {'campaign-my3063-original-hive-society-grid-hydroponics-notice-t970.png': ('Sky Hydroponics Lab',
                                                                            'e68540bca0ab8d24eec5ba23ddaf44ea3df8b799ca7f727bd2207728227b779c'),
 'campaign-my3062-original-pending-first-t970.png': ('Orbital Power Transmitter',
                                                     'a80ba484bff02e1d93f4353ec630a8a635795d6d044893f8f88e5ed086675ae3')}
BRACKET_SOURCE = {'name': 'campaign-my3084-original-market-native-transitions-t990.private.jsonl',
 'sha256': 'ae27f8426410ef73208f97ec316a48f4d308b2193c4be1c89305006831a21279'}

START = 'campaign-my3081-t980-verified-map'
FINAL = 'campaign-my3091-t990-verified-map'
ONSET = 'campaign-my3070-original-hercules-perihelion-t970'
RECESSION = 'campaign-my3090-original-hercules-perihelion-recession-t990'
MARKETS = tuple(f'campaign-my{year}-hive-market-initiative-notice-t990' for year in range(3082, 3092))
SETTLED_MARKETS = (START, *(f'MY{y}' for y in range(3082, 3092)))
MARKET_READS = (*SETTLED_MARKETS, *MARKETS, FINAL)
NOTICE_OK = [182, 422, 840, 442]
MATCHED_OK = [NOTICE_OK, '3829b29dd7580f147a74bd272c7a7bd34658bbeba6a29f7c602764700e1d440b']
EVENTS = {int(key.rsplit('-', 2)[-2]): key for key in NAMED if '-event-' in key}
LINKS = (
    (3476, RECESSION, 'ok'),
    *((i, stage, 'ok') for i, stage in zip(MARKET_ACKS, MARKETS, strict=True)),
    *((i, stage, 'ok') for i, stage in EVENTS.items()),
)
ORBITAL_BY_YEAR = {
    year: tuple(sorted(key for key in NAMED if key.startswith(f'campaign-my{year}-hive-orbital-')))
    for year in range(3082, 3092)
}
ORDER = ('MY3081', START, *(key for year in range(3082, 3092) for key in (
    *ORBITAL_BY_YEAR[year],
    MARKETS[year - 3082],
    *((RECESSION,) if year == 3090 else ()),
    f'campaign-my{year}-gaian-children-riots-t990',
    f'campaign-my{year}-gaian-children-riots-proceed-selected-t990',
    f'MY{year}',
)), FINAL)


def action_links(stages, actions):
    journal = {entry['index']: entry for entry in actions}
    links = sorted(LINKS)
    for index, identity, element in links:
        paint, = [p for p in stages[identity]['paint'] if p['id'] == element]
        x, y = journal[index]['point']
        x0, y0, x1, y1 = paint['bounds']
        require(x0 <= x < x1 and y0 <= y < y1, 'Original click misses measured control')
    return [{'index': index, 'stage': identity, 'element': element} for index, identity, element in links]


def project(root):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T990 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 253
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T990 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-990.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T990 follow-on receipt')
    proof = sealed(proof_name)
    wanted = {a['index'] for a in INPUTS}
    actions = [normalize_action(entry) for entry in proof['original_actions'] if entry['index'] in wanted]
    require(actions == INPUTS, 'Original scoped input journal differs')
    journal = {entry['index']: entry for entry in actions}
    require(files['session.private.json']['sha256'] == SESSION_SHA, 'Original session digest differs')
    session = sealed('session.private.json')
    require(all(session[key] == value for key, value in CAMPAIGN_PROVENANCE.items()), 'Original session differs')
    worlds, stages, raw = {}, {}, {}

    def stage(identity, state_name, frame_name, state, paint):
        sealed(frame_name, binary=True)
        source = {'checkpoint_sha256': files[state_name]['sha256'], 'frame_sha256': files[frame_name]['sha256']}
        current = {'id': identity, 'year': 2100 + state['native']['turn'],
                   'source_label_year': source_label_year(identity),
                   'source': source, 'paint': paint,
                   **state_reference(state, worlds)}
        raw[identity], stages[identity] = state, current
        return current

    def witness(identity, suffix, *, stem=None, frame_key='frame_sha256'):
        name = f'{stem or identity}.{suffix}.private.json'
        data = sealed(name)
        current = stages[identity]
        require(data[frame_key] == current['source']['frame_sha256'], f'Original {suffix} frame differs')
        current['source'][f'{suffix}_sha256'] = files[name]['sha256']
        return data

    for fact in proof['all_worlds']:
        year = fact['calendar']['year']
        native, frame = fact['native_world'], fact['map_frame']
        require(all(files[item['source']]['sha256'] == item['sha256'] for item in (native, frame)),
                'Sealed settled stage references differ')
        record = sealed(native['source'])
        identity = f'MY{year}'
        require(identity not in stages and (record['year'], record['native_turn'], record['completed_turns'])
                == (year, year - 2100, year - 2101), 'Duplicate or mismatched settled calendar')
        require(record['research_changes'] == fact['research_changes'], 'Sealed original research rows differ')
        paint = [row(obj['id'], obj['painted_label'], obj['bounds']) for obj in fact['original_hud']
                 if obj['agrees_with_expected']]
        current = stage(identity, native['source'], frame['source'], record['state'], paint)
        current['source']['paint_source_sha256'] = FOLLOW_ON_SHA
        current['research_changes'] = record['research_changes']
    require(stages.keys() == {f'MY{y}' for y in range(3081, 3092)}, 'Unexpected T990 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, frame_name(stem), sealed(name), [])


    executable = CAMPAIGN_PROVENANCE['executable_sha256']

    def pinned(name, digest):
        require(files[name]['sha256'] == digest, f'Original receipt digest differs: {name}')
        return sealed(name)

    market = pinned(MARKET_AUDIT, MARKET_AUDIT_SHA)
    require(market['unmeasured_native_turns'] == []
            and market['actual_team_slots'] == [f'player:{i}' for i in range(1, 8)]
            and len(market['points']) == 11 and len(market['market_notice_stages']) == 10,
            'Original Market observation coverage differs')
    points = {p['original_world']['name']: p for p in (*market['points'], *market['market_notice_stages'])}
    market_raw = {}
    for identity in MARKET_READS:
        current = stages[identity]
        stem = source_stem(identity)
        data = witness(identity, 'market-campaign', stem=stem)
        market_raw[identity] = data
        require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and (data['native_turn'], data['year']) == (current['native']['turn'], current['year'])
                and data['original_executable_sha256'] == executable and data['session_sha256'] == SESSION_SHA,
                'Original Market source or clock differs')
        current['market_witness'] = {key: data[key] for key in (
            'faction_market_native_fields', 'faction_energy', 'original_installed_headquarters', 'actual_diplomacy_context')}
        if identity == FINAL:
            continue
        point = points[stem + '.private.json']
        require(point['measured_market'] == {'name': stem + '.market-campaign.private.json',
                                            'sha256': current['source']['market-campaign_sha256']}
                and point['original_world']['sha256'] == current['source']['checkpoint_sha256']
                and point['original_frame'] == {'name': frame_name(identity), 'sha256': current['source']['frame_sha256']}
                and (point['all_faction_market'], point['all_faction_treasury'], point['installed_headquarters'])
                    == (data['faction_market_native_fields'], data['faction_energy'], data['original_installed_headquarters']),
                'Original Market audit point differs from native witness')
        if identity in MARKETS:
            ack = point['original_acknowledgment']
            index = MARKET_ACKS[MARKETS.index(identity)]
            input_frame = ack['original_before_frame']
            require(point['painted_OK'] == NOTICE_OK and ack['point'] == journal[index]['point'] == [511, 432]
                    and ack['input_index'] == index and input_frame['name'] == f'action-{index}-before.png'
                    and SHA256.fullmatch(input_frame['sha256']), 'Original Market acknowledgment differs')
            if input_frame['name'] in files:
                sealed(input_frame['name'], binary=True)
                require(files[input_frame['name']]['sha256'] == input_frame['sha256'], 'Original Market input frame differs')
            current['source'].update(market_notice_audit_sha256=MARKET_AUDIT_SHA,
                                     ack_before_frame_sha256=input_frame['sha256'])
            current['displayed_market_deadline_year'] = point['painted_deadline']
            current['paint'] = notice_paint(point['painted_headlines'], NOTICE_OK)

    facility = pinned(FACILITIES, FACILITIES_SHA)
    baseline = facility['prior_live_facility_source']
    require(baseline == {'name': 'my3081.market-campaign.private.json', 'sha256': files['my3081.market-campaign.private.json']['sha256']}
            and facility['market_audit'] == {'name': MARKET_AUDIT, 'sha256': MARKET_AUDIT_SHA}
            and facility['native_turns'] == list(range(981, 992)) and facility['gaian_credits'] == [0] * 11,
            'Original facility and market flow provenance differs')
    baseline_data = witness('MY3081', 'market-campaign', stem='my3081')
    require(baseline_data['checkpoint_sha256'] == stages['MY3081']['source']['checkpoint_sha256']
            and baseline_data['original_executable_sha256'] == executable and baseline_data['session_sha256'] == SESSION_SHA,
            'Original facility baseline chronology differs')
    bits = facility['same_native_gaian_installed_facility_bits']
    for identity in SETTLED_MARKETS:
        current = stages[identity]
        detail = baseline_data if identity == START else market_raw[identity]
        require(detail['original_gaian_installed_bits'] == bits
                and detail['faction_energy']['player:1'] == 0, 'Original facility or treasury baseline differs')
        current['source']['facility_stability_sha256'] = FACILITIES_SHA
        if identity == START:
            current['source']['facility_baseline_sha256'] = baseline['sha256']
        current['city_facility_witnesses'] = [
            {'city_name': label, 'base': native_city(raw[identity]['native'], 1, bit['tile']),
             'installed_facility_ids': installed_ids(bit['bits_hex'])}
            for label, bit in zip(('Children of Earth', 'Resplendent Oak'), bits, strict=True)]
    require(facility['observed_economic_samples'] == BRACKET_SOURCE
            and facility['observed_economic_sample_count'] == 93
            and files[BRACKET_SOURCE['name']]['sha256'] == BRACKET_SOURCE['sha256'],
            'Original economic bracket source differs')
    brackets = economic_brackets(sealed(BRACKET_SOURCE['name'], binary=True))

    hercules = pinned(HERCULES_AUDIT, HERCULES_AUDIT_SHA)
    require(hercules['native_elapsed_between_notices'] == 20
            and len(hercules['actual_notice_stages']) == 2, 'Original Hercules source scope differs')
    onset, recession = hercules['actual_notice_stages']
    require(onset['all_seven_world']['name'] == ONSET + '.private.json'
            and onset['frame']['name'] == frame_name(ONSET)
            and all(files[r['name']]['sha256'] == r['sha256'] for r in (onset['all_seven_world'], onset['frame'])),
            'Original historical Hercules onset source differs')
    earlier_world = sealed(onset['all_seven_world']['name'])
    sealed(onset['frame']['name'], binary=True)
    require(earlier_world['native']['turn'] == onset['native_turn'] == 970
            and [p['id'] for p in earlier_world['native']['players']] == list(range(1, 8)),
            'Original historical Hercules onset clock differs')
    current = stages[RECESSION]
    require(recession['all_seven_world'] == {'name': RECESSION + '.private.json', 'sha256': current['source']['checkpoint_sha256']}
            and recession['frame'] == {'name': frame_name(RECESSION), 'sha256': current['source']['frame_sha256']}
            and normalize_action(recession['original_acknowledgment']['action']) ==
                next(a for a in INPUTS if a['index'] == 3476),
            'Original Hercules recession source or journal differs')
    for notice in (onset, recession):
        require(notice['original_acknowledgment']['frame']['sha256'] == notice['frame']['sha256'],
                'Original Hercules notice and pre-input frames differ')
    current['source']['hercules_audit_sha256'] = HERCULES_AUDIT_SHA
    current['paint'] = notice_paint(recession['painted_lines'], recession['original_ok'])
    orbital = {}
    for index, identity in EVENTS.items():
        name = identity + '.receipt.private.json'
        data = sealed(name)
        current = stages[identity]
        building, known_digest = HISTORICAL_ORBITAL[data['known_measured_frame']]
        city_name, tile = orbital_site(building)
        site = native_city(raw[identity]['native'], 2, tile)
        require(data['original_frame'] == frame_name(identity)
                and data['original_frame_sha256'] == current['source']['frame_sha256']
                and data['original_world_sha256'] == current['source']['checkpoint_sha256']
                and data['known_measured_frame_sha256'] == known_digest
                and (data['native_turn'], data['pending']) == (current['native']['turn'], current['native']['turn'] + 1)
                and data['original_control'] == NOTICE_OK and data['original_click'] == journal[index]['point']
                and data['exact_city'] == site and MATCHED_OK in data['original_matching_regions'],
                'Original orbital notice or matched control differs')
        current['source']['receipt_sha256'] = files[name]['sha256']
        current['paint'] = [row('ok', 'OK', data['original_control'])]
        current['original_builders'] = {'current_original_cities': [{'city_name': city_name, 'city': site}]}
        current['reported_building'] = building
        orbital[str(index)] = {k: data[k] for k in (
            'original_frame_sha256', 'original_world_sha256', 'known_measured_frame', 'known_measured_frame_sha256',
            'original_matching_regions', 'original_control', 'original_click', 'exact_city')}
        orbital[str(index)]['source_sha256'] = files[name]['sha256']
    for group in ORBITAL_BY_YEAR.values():
        for identity in group:
            if identity not in EVENTS.values():
                stages[identity]['input_link_status'] = 'no measured pre-input control binding'
    for year in range(3082, 3092):
        for suffix in ('riots', 'riots-proceed-selected'):
            identity = f'campaign-my{year}-gaian-children-{suffix}-t990'
            stages[identity]['city_witness'] = {'base': native_city(raw[identity]['native'], 1, [0, 38])}

    current = stages['MY3091']
    data = witness('MY3091', 'dust-cloud', stem='my3091')
    require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and (data['native_turn'], data['year']) == (991, 3091), 'Original terminal intake source differs')
    current['intake_witness'] = dust_fields(data)
    data = witness('MY3091', 'living-refinery-and-aerospace', stem='my3091', frame_key='source_frame_sha256')
    require(data['source_checkpoint'] == 'my3091.private.json' and data['source_frame'] == 'my3091-map.png'
            and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and data['source_original_session_sha256'] == SESSION_SHA
            and (data['native_turn'], data['actual_year']) == (991, 3091), 'Original final queue source differs')
    current['project_readback'] = {key: data[key] for key in (
        'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}

    result = {
        'market': {'source_sha256': MARKET_AUDIT_SHA, 'settled_stages': list(SETTLED_MARKETS)},
        'economic_brackets': {'source_sha256': FACILITIES_SHA, 'sample_source': BRACKET_SOURCE,
                              'native_turns': facility['native_turns'], 'gaian_credits': facility['gaian_credits'],
                              'elapsed_previously_measured_deadline': facility['previously_measured_deadline_now_elapsed'],
                              'deadline_at_native_990': facility['active_deadline_and_stake_at_that_earlier_date'],
                              'final_market': facility['actual_final_market'], 'samples': brackets},
        'hercules': {'source_sha256': HERCULES_AUDIT_SHA, 'native_elapsed_between_notices': 20,
                     'notices': [onset, recession],
                     'settled_actor_counts': hercules['intervening_settled_native_actor_counts'],
                     'native_life_change_attribution': hercules['native_life_change_attribution']},
        'orbital': orbital,
    }
    research_name = 'research-observed-my3081-my3091.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (3081, 3091)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(3081, 3092)), 'Original annual research differs')
    for point in research['points']:
        year = point['year']
        require(point['checkpoint'] == f'my{year}.private.json'
                and files[point['checkpoint']]['sha256'] == point['sha256'], 'Annual research checkpoint differs')
        validate_research_point(point, stages[f'MY{year}'], raw[f'MY{year}']['native'])
    for identity in (START, FINAL):
        name = identity + '.terminal.private.json'
        require(identity != FINAL or files[name]['sha256'] == TERMINAL_HASH, 'Original final terminal digest differs')
        terminal, source = sealed(name), stages[identity]['source']
        turn, modal, cities, units = NAMED[identity]
        require(terminal['world'] == raw[identity]
                and all(terminal['context'][k] == v for k, v in
                        {'turn': turn, 'modal_flag': modal, 'human_mask': 2, 'alive_mask': 7,
                         'base_count': cities, 'unit_count': units}.items())
                and terminal['native_checkpoint_sha256'] == source['checkpoint_sha256']
                and terminal['frame_sha256'] == source['frame_sha256']
                and terminal['original_executable_sha256'] == executable, 'Original terminal witness differs')
        source['terminal_source_sha256'] = files[name]['sha256']

    saves = []
    for turn, *_ in SAVES:
        edge = proof['sources_saves'][str(turn)]
        require(edge['save']['source'] == f'TRACE{turn}.SAV'
                and edge['receipt']['source'] == f'save-{turn}.private.json', 'Original save names differ')
        for kind in ('save', 'receipt'):
            ref = edge[kind]
            require(all(ref[key] == files[ref['source']][key] for key in ('sha256', 'bytes')),
                    'Save Game manifest reference differs')
        data = sealed(edge['save']['source'], binary=True)
        receipt = sealed(edge['receipt']['source'])
        require(edge['receipt']['sha256'] == SAVE_HASHES[turn]
                and sha256(data).hexdigest() == receipt['sha256'] and len(data) == receipt['byte_count'],
                'Sealed original Save Game differs')
        saves.append({key: receipt[key] for key in SAVE_FIELDS} | {'receipt_sha256': SAVE_HASHES[turn]})
        if turn == 990:
            image = 'save-990-named.png'
            sealed(image, binary=True)
            stages[FINAL]['paint_witnesses'] = [{
                'id': 'save-990-named', 'source': {'frame_sha256': files[image]['sha256'],
                                                 'save_receipt_sha256': SAVE_HASHES[turn]},
                'viewport_size': COORDINATES['viewport_size'], 'coordinate_space': COORDINATES['paint'],
                'paint': receipt['viewport_controls'] + [
                    row('filename-field', 'Save filename field', receipt['filename_field_bounds']),
                    row('filename-ink', 'Painted filename', receipt['painted_filename_ink_bounds'])],
            }]
    doc = {'version': 1, 'mode': 'one consecutive original campaign', 'coordinates': COORDINATES,
           'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA,
                                               'owner_reported_tar_sha256': TAR_SHA},
           'route': [stages[key] for key in ORDER], 'worlds': worlds, 'original_inputs': actions,
           'input_control_links': action_links(stages, actions),
           'save_receipts': saves, 'audit': result,
           'research_source': {'source_sha256': files[research_name]['sha256'], 'definition_labels': LABELS}}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T990 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA,
                'owner_reported_tar_sha256': TAR_SHA}, 'T990 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T990 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': SAVE_HASHES[values[0]]}
                                        for values in SAVES],
            'T990 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 3081])
                              if settled else NAMED[identity])
        display_year = source_label_year(identity)
        require(stage['source_label_year'] == display_year and stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                f'Invalid T990 stage, native clock or source at {identity}')
        validate_workers(native)
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T990 element')
        for p in paint:
            row(p['id'], p['label'], p['bounds'])
        if settled:
            require({(p['id'], p['label']) for p in paint if p['id'] in ('mission-year', 'turn-complete')} == {
                ('mission-year', f"MISSION YEAR {stage['year']}"), ('turn-complete', 'TURN COMPLETE')},
                'Original settled HUD differs')
            players = native['players']
            changes = stage['research_changes']
            require(changes.keys() == {str(p['id']) for p in players}, 'Incomplete settled research')
            if previous is not None:
                expected = {str(p['id']): {
                    'acquired': sorted(set(p['owned_tech_ids']) - set(prior['owned_tech_ids'])),
                    'target_before': prior['research_target'], 'target_after': p['research_target'],
                } for p, prior in zip(players, previous, strict=True)}
                require(changes == expected, 'Settled research differs from native player state')
            previous = players

    for identity, world in worlds.items():
        native = world['native']
        require(world_hash(world) == identity and SHA256.fullmatch(world['tile_grid_sha256'])
                and native['map'] == {'width': 40, 'height': 80}
                and [p['id'] for p in native['players']] == list(range(1, 8))
                and [p['id'] for p in native['players'] if p['is_human']] == [1]
                and world['relationships'].keys() == {f'player:{i}' for i in range(1, 8)},
                'Invalid native world, grid digest or faction roster')
        registry = {entry['slot'] for entry in world['prototype_registry']}
        require(len(registry) == len(world['prototype_registry'])
                and all(unit['prototype_id'] in registry for unit in native['units']), 'Invalid prototype references')
        for domain in ('bases', 'units'):
            actors, locations = native[domain], world['entity_locations'][domain]
            require(len(actors) == len(locations) == len({actor['runtime_id'] for actor in actors}),
                    f'Invalid native {domain} roster')
            for actor, location in zip(actors, locations, strict=True):
                x, y, owner = actor['x'], actor['y'], actor['owner']
                require(native_tile(x, y) and owner in range(8)
                        and (actor['runtime_id'], owner, [x, y])
                        == (location['native_slot'], location['owner'], location['tile'])
                        and 0 <= location['tile_visibility_mask'] <= 255, 'Native actor location differs')
        require(len(world['queues']) == len(native['bases']), 'Incomplete native city queues')
        for queue, city in zip(world['queues'], native['bases'], strict=True):
            require((queue['base_slot'], queue['owner'], queue['tile'], queue['project'], queue['minerals'])
                    == (city['runtime_id'], city['owner'], [city['x'], city['y']], city['project_id'],
                        city['raw_minerals']) and isinstance(queue['waiting'], list), 'Native city queue differs')

    reject_glyph_matrices(doc)

    audits = doc['audit']
    require(audits.keys() == {'market', 'economic_brackets', 'hercules', 'orbital'}, 'Original T990 audit inventory differs')
    validate_markets(stages, worlds, audits['market'])
    validate_economy(stages, worlds, audits['economic_brackets'])
    validate_hercules(stages, worlds, audits['hercules'])
    validate_orbital(stages, worlds, audits['orbital'])
    require(stages[FINAL]['source']['terminal_source_sha256'] == TERMINAL_HASH
            and stages[START]['world'] == stages['MY3081']['world']
            and stages[FINAL]['world'] == stages['MY3091']['world'], 'Original continuation seam differs')
    save_view, = stages[FINAL]['paint_witnesses']
    require(save_view['id'] == 'save-990-named'
            and save_view['source']['save_receipt_sha256'] == SAVE_HASHES[990]
            and SHA256.fullmatch(save_view['source']['frame_sha256'])
            and save_view['coordinate_space'] == COORDINATES['paint']
            and save_view['viewport_size'] == COORDINATES['viewport_size']
            and [p['bounds'] for p in save_view['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]],
            'Original Save Game paint witness differs')
    for p in save_view['paint']:
        row(p['id'], p['label'], p['bounds'])
    validate_intakes(stages['MY3091']['intake_witness'], worlds[stages[FINAL]['world']])
    project = stages['MY3091']['project_readback']
    require(project['project_id'] == 93
            and all(queue_fields(q) in worlds[stages[FINAL]['world']]['queues'] for q in project['city_queues_and_names']),
            'Original final queue and named project differ')
    research = doc['research_source']
    require(research.keys() == {'source_sha256', 'definition_labels'}
            and SHA256.fullmatch(research['source_sha256']) and research['definition_labels'] == LABELS,
            'Original annual research receipt differs')
    for offset, labs in enumerate(LABS):
        stage = stages[f'MY{3081 + offset}']
        gaia, hive = worlds[stage['world']]['native']['players'][:2]
        require(tuple((p['research_target'], p['research_accumulated']) for p in (gaia, hive)) == labs
                and {owner: changes['acquired'] for owner, changes in stage['research_changes'].items()}
                    == {str(o): [] for o in range(1, 8)},
                'Original annual research differs')


def validate_markets(stages, worlds, audit):
    require(audit == {'source_sha256': MARKET_AUDIT_SHA, 'settled_stages': list(SETTLED_MARKETS)}
            and {key for key, stage in stages.items() if 'market_witness' in stage} == set(MARKET_READS),
            'Original Market endpoint inventory differs')
    for key in MARKET_READS:
        stage = stages[key]
        data = stage['market_witness']
        world = worlds[stage['world']]
        fields = data['faction_market_native_fields']
        require(fields.keys() == {f'player:{i}' for i in range(1, 8)}
                and all(v.keys() == {'deadline_turn', 'stake'} and all(type(n) is int for n in v.values())
                        for v in fields.values()) and data['faction_energy'] == energies(world)
                and data['faction_energy']['player:1'] == 0
                and data['actual_diplomacy_context']['modal'] == stage['native']['modal'],
                'Original Market channels, treasury or modality differ')
        hqs = data['original_installed_headquarters']
        require(len(hqs) == 2 and {(h['owner'], h['native_base_slot'], tuple(h['tile']), h['name']) for h in hqs}
                == {(1, 38, (0, 38), 'Children of Earth'), (2, 0, (1, 3), 'The Hive')}
                and all(h['native_base'] == native_city(world['native'], h['owner'], h['tile']) for h in hqs),
                'Original Market headquarters differ')
    for key, year, treasury in zip(MARKETS, range(3101, 3111), MARKET_TREASURIES, strict=True):
        stage = stages[key]
        data = stage['market_witness']
        require(stage['displayed_market_deadline_year'] == year
                and data['faction_market_native_fields']['player:2'] == {'deadline_turn': year - 2100, 'stake': 1000}
                and data['faction_energy']['player:2'] == treasury
                and stage['source']['market_notice_audit_sha256'] == MARKET_AUDIT_SHA
                and SHA256.fullmatch(stage['source']['ack_before_frame_sha256'])
                and row('ok', 'OK', NOTICE_OK) in stage['paint']
                and any(str(year) in p['label'] and p['bounds'] == [389, 333, 718, 348] for p in stage['paint']),
                'Original Market notice paint or due date differs')
    require(stages['MY3091']['market_witness']['faction_energy']['player:2'] == 8820
            and stages[FINAL]['market_witness']['faction_market_native_fields']['player:2']
                == {'deadline_turn': 1010, 'stake': 1000},
            'Original terminal Market readback differs')
def validate_orbital(stages, worlds, audit):
    require(audit.keys() == {str(index) for index in EVENTS}, 'Original orbital receipt inventory differs')
    for index, key in EVENTS.items():
        data = audit[str(index)]
        stage = stages[key]
        building, known_digest = HISTORICAL_ORBITAL[data['known_measured_frame']]
        city_name, tile = orbital_site(building)
        city = native_city(worlds[stage['world']]['native'], 2, tile)
        require(data['exact_city'] == city
                and stage['original_builders']['current_original_cities'] == [{'city_name': city_name, 'city': city}]
                and stage['reported_building'] == building
                and data['original_frame_sha256'] == stage['source']['frame_sha256']
                and data['original_world_sha256'] == stage['source']['checkpoint_sha256']
                and data['known_measured_frame_sha256'] == known_digest
                and data['source_sha256'] == stage['source']['receipt_sha256']
                and data['original_click'] == [511, 432]
                and data['original_control'] == NOTICE_OK and MATCHED_OK in data['original_matching_regions']
                and stage['paint'] == [row('ok', 'OK', NOTICE_OK)],
                'Original orbital matched frame, builder or control differs')
    for group in ORBITAL_BY_YEAR.values():
        for key in group:
            if key not in EVENTS.values():
                require(not stages[key]['paint']
                        and stages[key]['input_link_status'] == 'no measured pre-input control binding',
                        'Unmatched orbital notice contains inferred geometry')




def orbital_site(building):
    if building == 'Orbital Power Transmitter':
        return 'U.N. Headquarters', [14, 60]
    require(building == 'Sky Hydroponics Lab', 'Unknown original matched orbital building')
    return 'Society Grid', [17, 13]


def installed_ids(bits):
    require(isinstance(bits, str) and len(bits) == 24, 'Original installed facility field differs')
    return [i for i in range(96) if int.from_bytes(bytes.fromhex(bits), 'little') & (1 << i)]


# The sealed JSONL contains one provenance header and one row per passive read.
BRACKET_FIELDS = {'action_cursor', 'monotonic_ns', 'native_turn', 'diplomacy_context',
                  'all_seven_balances', 'all_seven_markets'}


def economic_brackets(content):
    header, *records = content.splitlines()
    provenance = json.loads(header)
    require(provenance.keys() == {'scope', 'original_executable_sha256', 'session_sha256'}
            and provenance['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256']
            and provenance['session_sha256'] == SESSION_SHA, 'Original economic reader provenance differs')
    samples = [{'line': number, 'line_sha256': sha256(record).hexdigest()} | json.loads(record)
               for number, record in enumerate(records, 2)]
    validate_brackets(samples)
    return samples


def integer_fields(row, fields):
    return isinstance(row, dict) and row.keys() == fields and all(type(value) is int for value in row.values())


def validate_brackets(samples):
    require(len(samples) == 93, 'Original economic bracket sample count differs')
    factions = {f'player:{owner}' for owner in range(1, 8)}
    previous_time = -1
    for number, sample in enumerate(samples, 2):
        require(sample.keys() == BRACKET_FIELDS | {'line', 'line_sha256'} and sample['line'] == number
                and SHA256.fullmatch(sample['line_sha256']), 'Original economic bracket source ordinal differs')
        require(all(type(sample[k]) is int for k in ('action_cursor', 'monotonic_ns', 'native_turn'))
                and sample['monotonic_ns'] > previous_time, 'Original economic sample time or cursor differs')
        previous_time = sample['monotonic_ns']
        markets = sample['all_seven_markets']
        require(integer_fields(sample['all_seven_balances'], factions)
                and isinstance(markets, dict) and markets.keys() == factions
                and all(integer_fields(row, {'deadline_turn', 'stake'}) for row in markets.values())
                and integer_fields(sample['diplomacy_context'], {'modal', 'commlink', 'session', 'peer_slot'}),
                'Original economic sample faction or context fields differ')


def validate_economy(stages, worlds, audit):
    require(audit['source_sha256'] == FACILITIES_SHA and audit['sample_source'] == BRACKET_SOURCE
            and audit['native_turns'] == list(range(981, 992)) and audit['gaian_credits'] == [0] * 11
            and audit['elapsed_previously_measured_deadline'] == 990
            and audit['deadline_at_native_990'] == stages['MY3090']['market_witness']['faction_market_native_fields']['player:2']
                == {'deadline_turn': 1009, 'stake': 1000}
            and audit['final_market'] == stages['MY3091']['market_witness']['faction_market_native_fields']['player:2']
                == {'deadline_turn': 1010, 'stake': 1000}, 'Original elapsed deadline or current Market readback differs')
    validate_brackets(audit['samples'])
    require(stages[MARKETS[1]]['native']['turn'] == 982 and stages['MY3083']['native']['turn'] == 983
            and stages[MARKETS[1]]['market_witness']['faction_energy']['player:2'] == 2768
            and stages['MY3083']['market_witness']['faction_energy']['player:2'] == 692,
            'Original MY3083 pending and settled treasury readbacks differ')
    for key, (deadline, stake, treasury) in zip(SETTLED_MARKETS, MARKET_SETTLED_VALUES, strict=True):
        stage = stages[key]
        market = stage['market_witness']
        require(market['faction_market_native_fields']['player:2'] == {'deadline_turn': deadline, 'stake': stake}
                and market['faction_energy']['player:2'] == treasury
                and market['faction_energy']['player:1'] == 0
                and stage['source']['facility_stability_sha256'] == FACILITIES_SHA,
                'Original settled treasury, stake or facility source differs')
        world = worlds[stage['world']]
        require(len(stage['city_facility_witnesses']) == 2, 'Original facility city inventory differs')
        for witness, tile, slot, known in zip(
                stage['city_facility_witnesses'], ([0, 38], [4, 38]), (38, 39),
                ([1, 3, 4, 6, 7, 24, 29], [3, 6, 11, 19, 24]), strict=True):
            require(witness['base'] == native_city(world['native'], 1, tile) and witness['base']['runtime_id'] == slot
                    and witness['installed_facility_ids'] == known, 'Original at-site facility census differs')


ONSET_LINES = [
    {'text': 'HERCULES (ALPHA CENTAURI B} IS APPROACHING PERIHELION! FOR THE', 'bounds': [389, 293, 817, 308]},
    {'text': 'NEXT 20 YEARS, WE EXPECT NATIVE LIFE ACTIVITY TO INCREASE', 'bounds': [389, 313, 768, 328]},
    {'text': 'DRAMATICALLY.', 'bounds': [389, 333, 473, 348]},
]
RECESSION_LINES = [
    {'text': 'HERCULES HAS RECEDED FROM PERIHELION. NATIVE LIFE ACTIVITY SHOULD', 'bounds': [389, 293, 832, 308]},
    {'text': 'RETURN TO NORMAL LEVELS.', 'bounds': [389, 313, 546, 325]},
]


def validate_hercules(stages, worlds, audit):
    require(audit['source_sha256'] == HERCULES_AUDIT_SHA and audit['native_elapsed_between_notices'] == 20
            and audit['native_life_change_attribution'] ==
                'Original notice describes expected activity; measured world counts are separate observations.',
            'Original Hercules audit scope differs')
    onset, recession = audit['notices']
    for data, key, turn, year, lines, index in (
            (onset, ONSET, 970, 3070, ONSET_LINES, 3172),
            (recession, RECESSION, 990, 3090, RECESSION_LINES, 3476)):
        ack = data['original_acknowledgment']
        require((data['native_turn'], data['mission_year'], data['painted_lines'], data['original_ok'])
                == (turn, year, lines, NOTICE_OK)
                and data['all_seven_world']['name'] == key + '.private.json'
                and data['frame']['name'] == frame_name(key)
                and all(SHA256.fullmatch(ref['sha256']) for ref in (data['all_seven_world'], data['frame'], ack['frame']))
                and ack['frame'] == {'name': f'action-{index}-before.png', 'sha256': data['frame']['sha256']}
                and normalize_action(ack['action']) == {'index': index, 'action': 'click', 'point': [511, 432],
                                                       'native_year': year},
                'Original Hercules notice glyph, clock or acknowledgment differs')
    current = stages[RECESSION]
    require(current['native']['turn'] == 990 and current['native']['modal'] == 1
            and current['source_label_year'] == 3090
            and current['source']['checkpoint_sha256'] == recession['all_seven_world']['sha256']
            and current['source']['frame_sha256'] == recession['frame']['sha256']
            and current['source']['hercules_audit_sha256'] == HERCULES_AUDIT_SHA
            and current['paint'] == notice_paint(RECESSION_LINES, NOTICE_OK),
            'Original Hercules recession stage differs')
    counts = audit['settled_actor_counts']
    require([entry['year'] for entry in counts] == list(range(3069, 3091)),
            'Original Hercules settled census coverage differs')
    for entry in counts:
        year = entry['year']
        roster = entry['all_faction_and_native_counts']
        require(entry['source']['name'] == f'my{year}.private.json' and SHA256.fullmatch(entry['source']['sha256'])
                and roster.keys() == {str(o) for o in range(8)}
                and all(type(n) is int and n >= 0 for n in roster.values()), 'Invalid Hercules census source')
        if year >= 3081:
            stage = stages[f'MY{year}']
            units = worlds[stage['world']]['native']['units']
            require(entry['source']['sha256'] == stage['source']['checkpoint_sha256']
                    and roster == {str(o): sum(unit['owner'] == o for unit in units) for o in range(8)},
                    'Original Hercules settled actor count differs from current world')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T990 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T990 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
