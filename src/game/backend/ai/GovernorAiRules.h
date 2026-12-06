#pragma once

#include "game/backend/ai/ColonyFormerUpgradeAiRules.h"

#include <algorithm>
#include <array>
#include <cstdint>
#include <limits>
#include <vector>

namespace game::backend::ai {

// ============================================================================
// 1. Specialist selection (`ai.strategy_best_specialist.v1`)
// ============================================================================

struct SpecialistRow {
	int prerequisite = -2; // -2 disabled, -1 always available, 0..6 tech bit
	int economy = 0;
	int psych = 0;
	int labs = 0;
};

struct BestSpecialistInput {
	int faction = 1;
	int population = 1;
	int minimum_size = 5;
	uint32_t known_mask = 0;
	std::array< SpecialistRow, 7 > specialists = {};
};

[[nodiscard]] inline int EvaluateBestSpecialist( const BestSpecialistInput& input ) noexcept {
	int best_slot = 0;
	int best_score = std::numeric_limits< int >::min();
	for ( int i = 0; i < 7; ++i ) {
		const auto& row = input.specialists[ static_cast< size_t >( i ) ];
		if ( row.prerequisite == -2 ) {
			continue;
		}
		if ( row.prerequisite >= 0 && ( ( input.known_mask >> row.prerequisite ) & 1u ) == 0u ) {
			continue;
		}
		int score = row.psych * 3;
		if ( input.population >= input.minimum_size ) {
			score += row.economy + row.labs;
		}
		if ( score > best_score ) {
			best_score = score;
			best_slot = i;
		}
	}
	return best_slot;
}

// ============================================================================
// 2. Governor worker assignment & base yield (`ai.strategy_base_yield.v1`)
// ============================================================================

enum class GovernorYieldMode : uint8_t {
	Computer = 0,
	Explore = 1,
	Discover = 2,
	Build = 3,
	Conquer = 4,
	All = 5,
};

struct BaseYieldInput {
	int faction = 1;
	int population = 1;
	int doctors = 0;
	GovernorYieldMode mode = GovernorYieldMode::Computer;
	StrategyTerrain background = StrategyTerrain::Arid;
	std::array< StrategyTerrain, 4 > tiles = {
		StrategyTerrain::Farm,
		StrategyTerrain::Mine,
		StrategyTerrain::Solar,
		StrategyTerrain::Forest,
	};
	int food_per_citizen = 2;
	int support = 0;
	std::array< int, 3 > satellites = { 0, 0, 0 };
	bool project = false;
	int base_x = 12;
	int base_y = 8;
};

struct BaseYieldResult {
	int worked_mask = 1;
	std::vector< std::array< int, 2 > > worked_tiles;
	int specialist_count = 0;
	std::vector< int > specialist_slots;
	int specialist_adjust = 0;
	std::array< int, 3 > intake = { 2, 1, 1 };
	int eco_damage = 0;
	int state_flags = 0;
};

namespace detail {

struct TileYieldInfo {
	int nut = 0;
	int min = 0;
	int ene = 0;
	int eco_base = 0;
	int eco_work = 0;
};

[[nodiscard]] constexpr TileYieldInfo GetStrategyTileYield( const StrategyTerrain t ) noexcept {
	switch ( t ) {
	case StrategyTerrain::Arid:      return { 0, 0, 0,  0, 0 };
	case StrategyTerrain::Moist:     return { 1, 0, 0,  0, 0 };
	case StrategyTerrain::Rainy:     return { 2, 0, 0,  0, 0 };
	case StrategyTerrain::Rolling:   return { 1, 1, 0,  0, 0 };
	case StrategyTerrain::Rocky:     return { 0, 1, 0,  0, 0 };
	case StrategyTerrain::River:     return { 1, 0, 1,  0, 0 };
	case StrategyTerrain::Farm:      return { 3, 0, 0,  1, 1 };
	case StrategyTerrain::Mine:      return { 0, 4, 0,  2, 2 };
	case StrategyTerrain::Solar:     return { 1, 1, 3,  1, 1 };
	case StrategyTerrain::Forest:    return { 1, 2, 1, -1, 0 };
	case StrategyTerrain::Monolith:  return { 2, 2, 2,  0, 0 };
	case StrategyTerrain::Borehole:  return { 0, 6, 6,  9, 1 };
	case StrategyTerrain::Fungus:    return { 0, 0, 0,  0, 0 };
	case StrategyTerrain::SeaFungus: return { 0, 0, 0,  0, 0 };
	case StrategyTerrain::Ocean:     return { 1, 0, 0,  0, 0 };
	case StrategyTerrain::Shelf:     return { 1, 0, 0,  0, 0 };
	case StrategyTerrain::Kelp:      return { 3, 0, 0,  1, 1 };
	case StrategyTerrain::Platform:  return { 2, 1, 0,  2, 2 };
	case StrategyTerrain::Tidal:     return { 3, 0, 3,  2, 2 };
	}
	return {};
}

struct GovernorModeWeights {
	int wn0 = 48;
	int wng = 72;
	int wns = 224;
	int wm0 = 48;
	int wml = 64;
	int wms = 64;
	int wmp = 16;
	int we0 = 24;
	int wel = 24;
};

[[nodiscard]] constexpr GovernorModeWeights GetGovernorWeights( const GovernorYieldMode mode ) noexcept {
	switch ( mode ) {
	case GovernorYieldMode::Conquer:
		return { 48, 68, 216, 48, 56, 64, 16, 24, 24 };
	case GovernorYieldMode::Build:
		return { 48, 96, 224, 56, 64, 64,  0, 36, 36 };
	case GovernorYieldMode::All:
		return { 40, 88, 216, 48, 64, 64,  8, 56, 56 };
	case GovernorYieldMode::Computer:
		return { 40, 96, 224, 48, 56, 64, 16, 36, 36 };
	case GovernorYieldMode::Explore:
		return { 48, 120, 256, 32, 64, 60, 16, 36, 36 };
	case GovernorYieldMode::Discover:
		return { 48, 88, 240, 16, 32, 32, 16, 48, 48 };
	}
	return {};
}

} // namespace detail

[[nodiscard]] inline BaseYieldResult EvaluateBaseYield( const BaseYieldInput& input ) {
	std::array< StrategyTerrain, 21 > board{};
	board.fill( input.background );
	board[ 2 ] = input.tiles[ 0 ];
	board[ 4 ] = input.tiles[ 1 ];
	board[ 6 ] = input.tiles[ 2 ];
	board[ 8 ] = input.tiles[ 3 ];

	std::array< detail::TileYieldInfo, 21 > info{};
	int eco_damage = 0;
	for ( int i = 1; i < 21; ++i ) {
		info[ static_cast< size_t >( i ) ] = detail::GetStrategyTileYield( board[ static_cast< size_t >( i ) ] );
		eco_damage += info[ static_cast< size_t >( i ) ].eco_base;
	}

	const int pop = input.population;
	const int w_tot = std::max( 0, pop - input.doctors );
	const int sat_n = std::min( pop, ( input.satellites[ 0 ] + 1 ) / 2 );
	const int sat_m = std::min( pop, ( input.satellites[ 1 ] + 1 ) / 2 );
	const int sat_e = std::min( pop, ( input.satellites[ 2 ] + 1 ) / 2 );

	int N = 2 + sat_n;
	int M = 1 + sat_m;
	int E = 1 + sat_e;
	const int need_n = pop * input.food_per_citizen;
	const auto w = detail::GetGovernorWeights( input.mode );

	int mask = 1;
	int state_flags = 0;
	int worked_surrounding = 0;
	constexpr int kScale = 1024;

	for ( int k = 0; k < w_tot; ++k ) {
		const int rem = w_tot - k;
		const int wm = ( M < input.support ? w.wms : ( M - input.support < 3 ? w.wml : w.wm0 ) ) +
		               ( input.project ? w.wmp : 0 );
		const int we = ( E < 2 ) ? w.wel : w.we0;
		const int ms = std::max( 2, M - input.support );
		const bool starving = ( N < need_n - ( rem - 1 ) );
		int best_i = -1;
		int best_s = -1;
		for ( int i = 1; i < 21; ++i ) {
			if ( ( mask & ( 1 << i ) ) != 0 ) {
				continue;
			}
			const auto& ti = info[ static_cast< size_t >( i ) ];
			if ( ti.nut == 0 && ti.min == 0 && ti.ene == 0 ) {
				continue;
			}
			int sn = 0;
			if ( ti.nut > 0 ) {
				if ( starving ) {
					sn = ( w.wns * ti.nut * kScale ) / ( N + ti.nut );
				} else {
					const int ng = std::min( ti.nut, std::max( 0, need_n + 2 - N ) );
					const int ne = ti.nut - ng;
					sn = ( ( w.wng * ng + w.wn0 * ne ) * kScale ) / ( N + ti.nut );
				}
			}
			const int sm = ( ti.min > 0 ) ? ( ( wm * ti.min * kScale ) / ( ms + ti.min ) ) : 0;
			const int se = ( ti.ene > 0 ) ? ( ( we * ti.ene * kScale ) / ( 4 * E + ti.ene ) ) : 0;
			const int s = sn + sm + se;
			if ( s > best_s ) {
				best_s = s;
				best_i = i;
			}
		}
		if ( best_i < 0 ) {
			break;
		}
		mask |= ( 1 << best_i );
		++worked_surrounding;
		const auto& picked = info[ static_cast< size_t >( best_i ) ];
		N += picked.nut;
		M += picked.min;
		E += picked.ene;
		if ( IsStrategyWaterTerrain( board[ static_cast< size_t >( best_i ) ] ) ) {
			state_flags |= 0x8000;
		}
	}

	BaseYieldResult res{};
	res.worked_mask = mask;
	res.intake = { N, M, E };
	res.state_flags = state_flags;
	for ( int i = 0; i < 21; ++i ) {
		if ( ( mask & ( 1 << i ) ) != 0 ) {
			res.worked_tiles.push_back( {
				input.base_x + detail::kRadius49Offsets[ static_cast< size_t >( i ) ][ 0 ],
				input.base_y + detail::kRadius49Offsets[ static_cast< size_t >( i ) ][ 1 ],
			} );
			if ( i >= 1 ) {
				eco_damage += info[ static_cast< size_t >( i ) ].eco_work;
			}
		}
	}
	res.eco_damage = eco_damage;
	res.specialist_count = std::max( 0, pop - worked_surrounding );
	res.specialist_slots.assign( static_cast< size_t >( res.specialist_count ), 0 );
	res.specialist_adjust = 0;
	return res;
}

} // namespace game::backend::ai
