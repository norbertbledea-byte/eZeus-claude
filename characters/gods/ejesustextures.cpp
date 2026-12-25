#include "ejesustextures.h"

#include <filesystem>
#include <memory>

#include "etexture.h"
#include "egamedir.h"
#include "textures/egametextures.h"

namespace {
const char* const gSizeNames[4] = {"15", "30", "45", "60"};

std::string jesusPath(const std::string& kind, const int dir, const int sizeId) {
    return eGameDir::exeDir() + "../Jesus/jesus_" + kind + "_" +
           std::to_string(dir) + "_" + gSizeNames[sizeId] + ".png";
}

// feet point inside a frame, in the 30-scale units used by texture offsets
const int gOffX = 57;
const int gOffY = 134;

bool loadStrip(SDL_Renderer* const r, const std::string& path,
               const int frames, eTextureCollection& coll) {
    const auto sheet = std::make_shared<eTexture>();
    if(!sheet->load(r, path)) return false;
    const int fw = sheet->width()/frames;
    const int fh = sheet->height();
    for(int i = 0; i < frames; i++) {
        auto& tex = coll.addTexture();
        tex = std::make_shared<eTexture>();
        tex->setParentTexture(SDL_Rect{i*fw, 0, fw, fh}, sheet);
        tex->setOffset(gOffX, gOffY);
    }
    return true;
}
}

bool eJesusHasSprites() {
    static int sHas = -1;
    if(sHas < 0) {
        sHas = std::filesystem::exists(jesusPath("walk", 0, 3)) ? 1 : 0;
    }
    return sHas == 1;
}

const eJesusTexs* eJesusTextures(const eTileSize size) {
    static std::unique_ptr<eJesusTexs> sTexs[4];
    static bool sTried[4] = {false, false, false, false};
    const int id = static_cast<int>(size);
    if(id < 0 || id > 3) return nullptr;
    if(sTried[id]) return sTexs[id].get();
    sTried[id] = true;
    if(!eJesusHasSprites()) return nullptr;
    const auto& bt = eGameTextures::buildings();
    if(id >= static_cast<int>(bt.size())) return nullptr;
    const auto r = bt[id].fRenderer;
    auto t = std::make_unique<eJesusTexs>();
    const auto loadKind = [&](const std::string& kind, const int frames,
                              const int dirs, std::vector<eTextureCollection>& colls) {
        for(int d = 0; d < dirs; d++) {
            colls.emplace_back(r);
            if(!loadStrip(r, jesusPath(kind, d, id), frames, colls.back())) return false;
        }
        return true;
    };
    bool ok = loadKind("walk", 16, 8, t->fWalk);
    ok = ok && loadKind("fight", 16, 8, t->fFight);
    ok = ok && loadKind("bless", 16, 8, t->fBless);
    ok = ok && loadKind("disappear", 20, 1, t->fDisappear);
    if(!ok) return nullptr;
    sTexs[id] = std::move(t);
    return sTexs[id].get();
}
