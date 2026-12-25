#include "egamewidget.h"
#include "buildings/ejesuschurch.h"
#include "widgets/eframedbutton.h"

#include "buildings/allbuildings.h"

#include "evectorhelpers.h"
#include "infowidgets/eagorainfowidget.h"
#include "infowidgets/echaracterinfowidget.h"
#include "infowidgets/ecommonhouseinfowidget.h"
#include "infowidgets/eheroshallinfowidget.h"
#include "infowidgets/ehippodromeinfowidget.h"
#include "infowidgets/esanctuaryinfowidget.h"
#include "infowidgets/estorageinfowidget.h"
#include "infowidgets/etradepostinfowidget.h"
#include "infowidgets/etriremewharfinfowidget.h"

#include "engine/egameboard.h"

eInfoWidget* eGameWidget::openInfoWidget(eBuilding* const b) {
    eInfoWidget* wid = nullptr;
    eAction closeAct;
    if(const auto house = dynamic_cast<eHouseBase*>(b)) {
        const auto w = new eCommonHouseInfoWidget(window(), this);
        w->initialize(house);
        wid = w;
    } else if(const auto stor = dynamic_cast<eTradePost*>(b)) {
        const auto storWid = new eTradePostInfoWidget(window(), this);
        const auto prevNext = [this, storWid, stor, closeAct](const bool next) {
            const auto pid = stor->playerId();
            const auto& board = stor->getBoard();
            std::vector<eTradePost*> posts;
            const auto cities = board.playerCitiesOnBoard(pid);
            for(const auto cid : cities) {
                const auto cboard = board.boardCityWithId(cid);
                const auto& cposts = cboard->tradePosts();
                for(const auto p : cposts) {
                    posts.emplace_back(p);
                }
            }
            if(posts.size() <= 1) return;
            int id = eVectorHelpers::index(posts, stor);
            if(next) {
                id++;
            } else {
                id--;
            }
            if(id < 0) id = posts.size() - 1;
            else if(id >= int(posts.size())) id = 0;
            {
                if(closeAct) closeAct();
                mInfoWidget = nullptr;
                removeWidget(storWid);
                storWid->deleteLater();
            }
            const auto post = posts[id];
            mInfoWidget = openInfoWidget(post);
            const auto tile = post->centerTile();
            viewTile(tile);
        };
        storWid->initialize(stor, prevNext);
        wid = storWid;
    } else if(const auto stor = dynamic_cast<eStorageBuilding*>(b)) {
        const auto storWid = new eStorageInfoWidget(window(), this);
        storWid->initialize(stor);
        wid = storWid;
    } else if(const auto hp = dynamic_cast<eHippodromePiece*>(b)) {
        const auto h = hp->hippodrome();
        if(h) {
            const auto hWid = new eHippodromeInfoWidget(window(), this, true, true);
            hWid->initialize(h);
            wid = hWid;
        }
    } else if(const auto hh = dynamic_cast<eHerosHall*>(b)) {
        const auto hhWid = new eHerosHallInfoWidget(window(), this, false, false);
        hhWid->initialize(hh);
        wid = hhWid;
    } else if(const auto tw = dynamic_cast<eTriremeWharf*>(b)) {
        const auto twWid = new eTriremeWharfInfoWidget(window(), this, false, false);
        twWid->initialize(tw);
        wid = twWid;
    } else if(const auto encl = dynamic_cast<eHorseRanchEnclosure*>(b)) {
        return openInfoWidget(encl->ranch());
    } else {
        eAgoraBase* a = nullptr;
        if(const auto aa = dynamic_cast<eAgoraBase*>(b)) {
            a = aa;
        } else if(const auto v = dynamic_cast<eVendor*>(b)) {
            a = v->agora();
        } else if(const auto v = dynamic_cast<eAgoraSpace*>(b)) {
            a = v->agora();
        } else if(const auto v = dynamic_cast<eRoad*>(b)) {
            a = v->underAgora();
        }
        if(a) {
            const auto aWid = new eAgoraInfoWidget(window(), this);
            aWid->initialize(a);
            wid = aWid;
        } else if(const auto s = dynamic_cast<eMonument*>(b)) {
            const auto sWid = new eSanctuaryInfoWidget(window(), this);
            sWid->initialize(s);
            wid = sWid;
        } else if(const auto sb = dynamic_cast<eSanctBuilding*>(b)) {
            return openInfoWidget(sb->monument());
        } else if(const auto eb = dynamic_cast<eEmployingBuilding*>(b)) {
            const auto ebWid = new eEmployingBuildingInfoWidget(
                                    window(), this, true, true);
            std::string title;
            std::string info;
            std::string employmentInfo;
            std::string additionalInfo;
            eBuilding::sInfoText(eb, title, info,
                                 employmentInfo,
                                 additionalInfo);
            ebWid->initialize(title, info, employmentInfo, eb, "");
            wid = ebWid;
        } else if(const auto p = dynamic_cast<ePalace*>(b)) {
            const auto pWid = new eInfoWidget(window(), this, true, true);
            std::string title;
            std::string info;
            std::string employmentInfo;
            std::string additionalInfo;
            eBuilding::sInfoText(p, title, info,
                                 employmentInfo,
                                 additionalInfo);
            pWid->initialize(title);
            pWid->addText(info);
            if(!employmentInfo.empty()) pWid->addText(employmentInfo);
            wid = pWid;
        } else if(const auto r = dynamic_cast<eRuins*>(b)) {
            const auto rWid = new eInfoWidget(window(), this, true, true);
            std::string title;
            std::string info;
            std::string employmentInfo;
            std::string additionalInfo;
            eBuilding::sInfoText(r, title, info,
                                 employmentInfo,
                                 additionalInfo);
            rWid->initialize(title);

            const auto wtype = r->wasType();
            if(wtype != eBuildingType::none) {
                const auto name = eBuilding::sNameForBuilding(wtype);
                rWid->addText(name);
            }
            rWid->addText(info);
            wid = rWid;
        } else if(const auto jc = dynamic_cast<eJesusChurch*>(b)) {
            const auto jWid = new eInfoWidget(window(), this, true, true);
            jWid->initialize(eBuilding::sNameForBuilding(b));
            const auto cw = jWid->addCentralWidget();
            const int cww = cw->width();
            const int pad = resolution().largePadding();
            const auto desc = new eLabel(window());
            desc->setNoPadding();
            desc->setSmallFontSize();
            desc->setWrapWidth(cww);
            desc->setText("The house of Jesus, protector of the city. He never leaves, "
                          "defeats every monster, invader and hostile god, and returns "
                          "from here if he is ever gone. Pray to him while your army "
                          "marches to war and he will join it.");
            desc->fitContent();
            cw->addWidget(desc);
            const auto reason = new eLabel(window());
            reason->setNoPadding();
            reason->setSmallFontSize();
            reason->setWrapWidth(cww);
            const auto pb = new eFramedButton("Pray to Jesus", window());
            pb->setUnderline(false);
            pb->fitContent();
            cw->addWidget(pb);
            cw->addWidget(reason);
            const auto board = mBoard;
            const auto cid = jc->cityId();
            pb->setPressAction([board, cid, reason, cw, pad]() {
                const auto msg = eJesusPray(*board, cid);
                reason->setText(msg);
                board->showTip(ePlayerCityTarget(cid), msg);
                reason->setLightFontColor();
                reason->fitContent();
                cw->stackVertically(pad);
            });
            cw->stackVertically(pad);
            pb->align(eAlignment::hcenter);
            wid = jWid;
        } else {
            const auto bWid = new eInfoWidget(window(), this, true, true);
            if(const auto r = dynamic_cast<eRoad*>(b)) {
                if(r->isRoadblock()) {
                    bWid->initialize(eLanguage::zeusText(155, 0));
                    bWid->addText(eLanguage::zeusText(155, 1));
                    wid = bWid;
                }
            }
            if(!wid) {
                const auto title = eBuilding::sNameForBuilding(b);
                bWid->initialize(title);
                wid = bWid;
            }
        }
    }
    if(wid) {
        addWidget(wid);
        wid->setX((width() - mGm->width() - wid->width())/2);
        wid->align(eAlignment::vcenter);
        wid->setCloseAction([this, wid, closeAct]() {
            if(closeAct) closeAct();
            mInfoWidget = nullptr;
            removeWidget(wid);
            wid->deleteLater();
        });
    }
    return wid;
}

eInfoWidget *eGameWidget::openInfoWidget(const std::vector<eCharacter*> chars) {
    const auto wid = new eCharacterInfoWidget(window(), this);
    wid->initialize(chars);
    if(wid) {
        addWidget(wid);
        wid->setX((width() - mGm->width() - wid->width())/2);
        wid->align(eAlignment::vcenter);
        wid->setCloseAction([this, wid]() {
            mInfoWidget = nullptr;
            removeWidget(wid);
            wid->deleteLater();
        });
    }
    return wid;
}
