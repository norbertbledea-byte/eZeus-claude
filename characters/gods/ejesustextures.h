#ifndef EJESUSTEXTURES_H
#define EJESUSTEXTURES_H

#include <vector>
#include "etexturecollection.h"
#include "engine/etile.h"

// Custom sprites for the protector "Jesus" (cheat build), loaded lazily from
// <eZeus>/Jesus/jesus_<kind>_<dir>_<size>.png strips.
struct eJesusTexs {
    std::vector<eTextureCollection> fWalk;
    std::vector<eTextureCollection> fFight;
    std::vector<eTextureCollection> fBless;
    std::vector<eTextureCollection> fDisappear; // one collection
};

// nullptr if the sprite files are missing (fallback: golden Zeus)
const eJesusTexs* eJesusTextures(const eTileSize size);
bool eJesusHasSprites();

#endif // EJESUSTEXTURES_H
