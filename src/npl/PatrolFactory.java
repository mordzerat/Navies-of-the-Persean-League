package npl;

import com.fs.starfarer.api.Global;
import com.fs.starfarer.api.campaign.CampaignFleetAPI;
import com.fs.starfarer.api.campaign.FactionDoctrineAPI;
import com.fs.starfarer.api.campaign.econ.MarketAPI;
import com.fs.starfarer.api.characters.PersonAPI;
import com.fs.starfarer.api.fleet.FleetMemberAPI;
import com.fs.starfarer.api.impl.campaign.fleets.FleetFactoryV3;
import com.fs.starfarer.api.impl.campaign.fleets.FleetParamsV3;
import com.fs.starfarer.api.impl.campaign.fleets.GenerateFleetOfficersPlugin;
import com.fs.starfarer.api.impl.campaign.ids.Factions;
import com.fs.starfarer.api.impl.campaign.ids.FleetTypes;
import com.fs.starfarer.api.impl.campaign.ids.Personalities;
import com.fs.starfarer.api.plugins.CreateFleetPlugin;

import java.util.Random;

/**
 * Delegate one vanilla route to the normal generator. The second hook sees the sorted,
 * pruned ships before officer skills, flagship, CR, and the fleet inflater are assigned.
 * Priority below MOD_GENERAL lets custom generators retain control.
 */
final class PatrolFactory implements CreateFleetPlugin {
    static final String COMMAND = "$npl_command";
    private final Commands commands;
    private Patrol current;
    final Commissioning commissioning = new Commissioning();

    PatrolFactory(Commands commands) { this.commands = commands; }

    private static final class Patrol {
        final FleetParamsV3 params;
        final Commands.Command command;
        final Random picks;
        boolean assigning, regional;
        Patrol(FleetParamsV3 params, Commands.Command command, Random picks) {
            this.params = params;
            this.command = command;
            this.picks = picks;
        }
    }

    Commands.Command eligible(FleetParamsV3 p) {
        if (!Factions.PERSEAN.equals(p.factionId) || p.source == null ||
                !Factions.PERSEAN.equals(p.source.getFactionId()) || p.timestamp == null ||
                p.random == null || !p.withOfficers || !standardAllocation(p.fleetType, p.combatPts) ||
                p.factionOverride != null || p.doctrineOverride != null || p.modeOverride != null ||
                p.flagshipVariant != null || p.flagshipVariantId != null || p.addShips != null ||
                p.commander != null || p.aiCores != null || p.averageSMods != null ||
                p.onlyRetainFlagship != null || p.ignoreMarketFleetSizeMult != null ||
                p.maxNumShips != null || p.minShipSize != 0 || p.maxShipSize != 1000 ||
                p.transportPts != 0 || p.linerPts != 0 || p.utilityPts != 0 ||
                p.qualityMod != 0 || p.officerLevelBonus != 0 || p.officerNumberBonus != 0 ||
                p.maxOfficersToAdd != null || p.officerNumberMult != 1f ||
                p.officerLevelLimit != 0 || p.commanderLevelLimit != 0 ||
                p.noCommanderSkills != null || p.forceAllowPhaseShipsEtc != null ||
                p.allWeapons != null || p.doNotPrune != null || p.onlyApplyFleetSizeToCombatShips != null)
            return null;
        Commands.Command c = commands.byMarket.get(p.source.getId());
        return c != null && c.share > 0 && c.patrolName(p.fleetType) != null ? c : null;
    }

    // MilitaryBase.getPatrolCombatFP() in 0.98.5. A timestamp alone also matches scripted fleets.
    static boolean standardAllocation(String type, float fp) {
        if (fp % 5 != 0) return false;
        if (FleetTypes.PATROL_SMALL.equals(type)) return fp >= 15 && fp <= 25;
        if (FleetTypes.PATROL_MEDIUM.equals(type)) return fp >= 30 && fp <= 45;
        if (FleetTypes.PATROL_LARGE.equals(type)) return fp >= 50 && fp <= 75;
        return false;
    }

    @Override public int getHandlingPriority(Object data) {
        return current == null && data instanceof FleetParamsV3 &&
                eligible((FleetParamsV3) data) != null ? 1 : -1;
    }

    // Both ports lack a Patrol HQ in vanilla. Their crews serve a tour with a sponsor
    // using one of its existing light routes. Never give a departed member a patrol.
    private Commands.Command detachment(FleetParamsV3 p, Commands.Command home, Random picks) {
        if (!FleetTypes.PATROL_SMALL.equals(p.fleetType)) return home;
        String host = p.source.getId();
        String guest;
        if ("laicaille_habitat".equals(host)) guest = "mairaath";
        else if ("kazeron".equals(host)) guest = "olinadu";
        else return home;
        if (picks.nextInt(5) != 0) return home;
        MarketAPI market = Global.getSector().getEconomy().getMarket(guest);
        Commands.Command visitor = commands.byMarket.get(guest);
        return market != null && Factions.PERSEAN.equals(market.getFactionId())
                && visitor != null && visitor.share > 0 ? visitor : home;
    }

    @Override public CampaignFleetAPI createFleet(FleetParamsV3 p) {
        Commands.Command c = eligible(p);
        FactionDoctrineAPI original = p.doctrineOverride;
        // The route supplies the seed, so an unloaded route can reconstruct the same patrol.
        Random picks = new Random(p.random.nextLong());
        boolean local = picks.nextInt(100) < c.share;
        if (local) c = detachment(p, c, picks);
        current = new Patrol(p, local ? c : null, picks);
        try {
            if (local) p.doctrineOverride = c.doctrine(p.source.getFaction().getDoctrine());
            CampaignFleetAPI fleet = FleetFactoryV3.createFleet(p);
            if (fleet != null && current.regional && Factions.PERSEAN.equals(fleet.getFaction().getId())) {
                fleet.setNoFactionInName(true);
                fleet.setName(c.patrolName(p.fleetType));
                fleet.getMemoryWithoutUpdate().set(COMMAND, c.id);
            }
            return fleet;
        } finally {
            p.doctrineOverride = original;
            current = null;
        }
    }

    final class Commissioning implements GenerateFleetOfficersPlugin {
        @Override public int getHandlingPriority(Object data) {
            if (current == null || current.command == null || current.assigning ||
                    !(data instanceof GenerateFleetOfficersPickData)) return -1;
            GenerateFleetOfficersPickData d = (GenerateFleetOfficersPickData) data;
            return d.params == current.params && Factions.PERSEAN.equals(d.fleet.getFaction().getId()) ? 1 : -1;
        }

        @Override public void addCommanderAndOfficers(CampaignFleetAPI fleet, FleetParamsV3 p, Random random) {
            Patrol patrol = current;
            patrol.assigning = true;
            try {
                try {
                    patrol.regional = Outfitter.select(fleet, p, patrol.command, patrol.picks);
                } catch (RuntimeException ex) {
                    Global.getLogger(PatrolFactory.class).warn("NPL retained League patrol at " + p.source.getId(), ex);
                }
                FleetFactoryV3.addCommanderAndOfficers(fleet, p, random);
                if (patrol.regional) {
                    int aggression = patrol.command.aggression;
                    // The normal officer picker reads the faction, not the per-fleet override.
                    for (FleetMemberAPI ship : fleet.getFleetData().getMembersListCopy()) {
                        PersonAPI captain = ship.getCaptain();
                        if (captain == null || captain.isDefault() || captain.isPlayer() || captain.isAICore()) continue;
                        if (aggression != 2) captain.setPersonality(personality(aggression, patrol.picks));
                    }
                }
            } finally {
                patrol.assigning = false;
            }
        }
    }

    static String personality(int aggression, Random random) {
        switch (aggression) {
            case 1: return Personalities.CAUTIOUS;
            case 3: return Personalities.AGGRESSIVE;
            case 4: return random.nextBoolean() ? Personalities.AGGRESSIVE : Personalities.RECKLESS;
            case 5: return Personalities.RECKLESS;
            default: return Personalities.STEADY;
        }
    }
}
