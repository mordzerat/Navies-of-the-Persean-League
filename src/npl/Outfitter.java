package npl;

import com.fs.starfarer.api.Global;
import com.fs.starfarer.api.campaign.CampaignFleetAPI;
import com.fs.starfarer.api.campaign.FactionAPI.ShipPickMode;
import com.fs.starfarer.api.campaign.FactionAPI.ShipPickParams;
import com.fs.starfarer.api.campaign.FleetDataAPI;
import com.fs.starfarer.api.combat.ShipHullSpecAPI;
import com.fs.starfarer.api.combat.ShipVariantAPI;
import com.fs.starfarer.api.fleet.FleetMemberAPI;
import com.fs.starfarer.api.fleet.FleetMemberType;
import com.fs.starfarer.api.fleet.ShipRolePick;
import com.fs.starfarer.api.impl.campaign.fleets.FleetFactoryV3;
import com.fs.starfarer.api.impl.campaign.fleets.FleetParamsV3;
import com.fs.starfarer.api.impl.campaign.ids.ShipRoles;
import com.fs.starfarer.api.util.Misc;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;

/** Rejection-sample stock picks so a rare hull stays rare and a missing pack is never queried. */
final class Outfitter {
    private Outfitter() {}

    static final class Budget {
        final int fpSlack;
        final float dpSlack;
        int fpDelta;
        float dpDelta;
        Budget(int fp, float dp) {
            fpSlack = Math.max(1, Math.round(fp * 0.04f));
            dpSlack = Math.max(1, Math.round(dp * 0.05f));
        }
        boolean fits(int fp, float dp) {
            return fpDelta + fp <= 0 && fpDelta + fp >= -fpSlack && Math.abs(dpDelta + dp) <= dpSlack;
        }
    }

    static String role(FleetMemberAPI m, boolean small) {
        if (m.isFighterWing() || m.isStation() || m.isCivilian() || m.isMothballed() || m.isPhaseShip()) return null;
        if (support(m.getHullSpec().getHullId())) return null;
        if (m.isCarrier()) {
            if (m.isCapital()) return ShipRoles.CARRIER_LARGE;
            if (m.isCruiser()) return ShipRoles.CARRIER_MEDIUM;
            if (m.isDestroyer()) return ShipRoles.CARRIER_SMALL;
            return null;
        }
        if (m.isCapital()) return ShipRoles.COMBAT_CAPITAL;
        if (m.isCruiser()) return ShipRoles.COMBAT_LARGE;
        if (m.isDestroyer()) return ShipRoles.COMBAT_MEDIUM;
        if (m.isFrigate()) return small ? ShipRoles.COMBAT_SMALL_FOR_SMALL_FLEET : ShipRoles.COMBAT_SMALL;
        return null;
    }

    private static boolean support(String hull) {
        return "nsp_upgradedmule".equals(hull) || "w_w_igneon".equals(hull)
                || "gemini".equals(hull) || "wayfarer".equals(hull);
    }

    static boolean select(CampaignFleetAPI fleet, FleetParamsV3 p, Commands.Command c, Random random) {
        FleetDataAPI data = fleet.getFleetData();
        List<FleetMemberAPI> members = data.getMembersListCopy();
        int fp = 0;
        float dp = 0;
        for (FleetMemberAPI ship : members) {
            if (role(ship, false) == null) continue;
            // Restricted, unique and unrecognized combat hulls retain their federal assignment.
            if (c.weight(ship.getHullSpec().getHullId()) == 0f) return false;
            fp += ship.getFleetPointCost();
            dp += ship.getUnmodifiedDeploymentPointsCost();
        }
        if (fp == 0) return false;
        Budget budget = new Budget(fp, dp);
        boolean small = fp < FleetFactoryV3.FLEET_POINTS_THRESHOLD_FOR_ANNOYING_SHIPS;
        ShipPickMode mode = Misc.getShipPickMode(p.source, p.factionId);
        Map<FleetMemberAPI, FleetMemberAPI> changes = new LinkedHashMap<FleetMemberAPI, FleetMemberAPI>();
        for (FleetMemberAPI old : members) {
            String role = role(old, small);
            if (role == null) continue;
            ShipHullSpecAPI base = old.getHullSpec();
            if (random.nextFloat() * 4f < c.weight(base.getHullId())) continue;
            int oldFP = old.getFleetPointCost();
            ShipPickParams pick = new ShipPickParams(mode, oldFP - budget.fpDelta, p.timestamp, true);
            // Draw from the actual supplying market, including modded variants, weights and import rules.
            for (int n = 0; n < 5; n++) {
                List<ShipRolePick> options = p.source.pickShipsForRole(role, p.factionId, pick, random, null);
                if (options == null || options.size() != 1) break;
                String variantId = options.get(0).variantId;
                ShipVariantAPI variant = Global.getSettings().getVariant(variantId);
                if (variant == null) continue;
                ShipHullSpecAPI spec = variant.getHullSpec();
                if (spec.getHullSize() != base.getHullSize() || spec.isCivilianNonCarrier()
                        || spec.isPhase() || random.nextFloat() * 4f >= c.weight(spec.getHullId())) continue;
                if (base.getHullId().equals(spec.getHullId())) break;
                if (!budget.fits(spec.getFleetPoints() - oldFP, spec.getSuppliesToRecover()
                        - old.getUnmodifiedDeploymentPointsCost())) continue;
                FleetMemberAPI next = Global.getFactory().createFleetMember(FleetMemberType.SHIP, variantId);
                if (!role.equals(role(next, small))) continue;
                int diff = next.getFleetPointCost() - oldFP;
                float cost = next.getUnmodifiedDeploymentPointsCost() - old.getUnmodifiedDeploymentPointsCost();
                if (!budget.fits(diff, cost)) continue;
                next.setShipName(old.getShipName());
                changes.put(old, next);
                budget.fpDelta += diff;
                budget.dpDelta += cost;
                break;
            }
        }
        // Nothing is edited while selecting. Never discard a ship until its successor is aboard.
        for (Map.Entry<FleetMemberAPI, FleetMemberAPI> e : changes.entrySet()) {
            data.addFleetMember(e.getValue());
            data.removeFleetMember(e.getKey());
        }
        if (!changes.isEmpty()) data.sort();
        return true;
    }
}
