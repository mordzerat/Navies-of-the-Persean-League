package headless;
import com.fs.starfarer.api.*;
import com.fs.starfarer.campaign.CampaignEngine;
import com.fs.starfarer.api.campaign.*;
import com.fs.starfarer.api.campaign.econ.*;
import java.util.*;
import com.fs.state.AppDriver;
import com.fs.starfarer.campaign.CampaignState;
import com.fs.starfarer.campaign.save.*;
import com.fs.starfarer.api.impl.campaign.procgen.StarAge;
import com.fs.starfarer.api.impl.campaign.econ.impl.MilitaryBase;
import com.fs.starfarer.api.impl.campaign.fleets.FleetFactory.PatrolType;
import com.fs.starfarer.api.impl.campaign.fleets.*;
import com.fs.starfarer.api.fleet.*;
import com.fs.starfarer.api.impl.codex.CodexDataV2;

public final class Runner {
    private static int wait;
    public static void frame() {
        System.setProperty("com.fs.starfarer.settings.paths.saves", System.getProperty("npl.saves"));
        if (wait==30) return;
        try {
            Object state=AppDriver.getInstance().getCurrentState();
            if(state==null || !state.getClass().getSimpleName().equals("TitleScreenState"))return;
            if (++wait<30)return;
            test();
            System.out.println("NPL_TEST PASS");
            System.out.flush();Runtime.getRuntime().halt(0);
        } catch(Throwable t) {
            t.printStackTrace(System.out);
            System.out.flush();Runtime.getRuntime().halt(3);
        }
    }
    static String start(CampaignState ui) throws Exception {
        if (Set.of("upgrade", "reloadbase").contains(System.getProperty("npl.mode", ""))) {
            var root = java.nio.file.Path.of(System.getProperty("npl.saves")).toRealPath();
            try (var files = java.nio.file.Files.list(root)) {
                var slots = files.filter(p -> java.nio.file.Files.isRegularFile(p.resolve("descriptor.xml"))).toList();
                check(slots.size()==1 && slots.get(0).toRealPath().getParent().equals(root), "expected one isolated control save");
                System.out.println("NPL_TEST loading isolated control campaign");
                return CampaignGameManager.o00000(slots.get(0).toString(),ui,ui);
            }
        }
        OOoO data=new OOoO();
        data.setSeedString("MN-6220161374455595110");
        data.setSeed(6220161374455595110L);
        data.setSectorAge(StarAge.AVERAGE);
        data.setSectorSize("small");
        data.setWithTimePass(false);
        data.setCampaignHelpEnabled(false);
        data.getPerson().getName().setFirst("Test");
        data.getPerson().getName().setLast("Captain");
        data.addStartingFleetMember("hammerhead_Balanced", FleetMemberType.SHIP);
        data.getStartingCargo().addCrew(150);
        data.getStartingCargo().addSupplies(100);
        data.getStartingCargo().addFuel(100);
        data.setDone(true);
        return CampaignGameManager.o00000(data,ui);
    }
    static void test() throws Exception {
        check(java.util.prefs.Preferences.userRoot().getClass().getName().equals("headless.TestPreferences$Node"),"Live JVM preferences forbidden");
        check(java.util.prefs.Preferences.userRoot().node("/com/fs/starfarer").get("continue",null)==null, "Expected blank test Continue slot");
        CampaignState ui=(CampaignState)AppDriver.getInstance().getSession().get("campaign state in session");
        System.out.println("NPL_TEST init "+ui+" "+System.getProperty("com.fs.starfarer.settings.paths.saves"));
        String result=start(ui);
        System.out.println("NPL_TEST creation "+result);
        CampaignEngine camp=CampaignEngine.getInstance();
        check(result==null, "campaign generation failed "+result);
        check(camp.getPlayerFleet()!=null, "missing player fleet");
        int local=0, federal=0, fp=0, dp=0, inflated=0;
        boolean npl=Global.getSettings().getModManager().isModEnabled("npl_navies");
        StringJoiner enabled = new StringJoiner("|");
        for (var mod : Global.getSettings().getModManager().getEnabledModsCopy()) enabled.add(mod.getId());
        System.out.println("NPL_ENABLED "+enabled);
        if (CodexDataV2.getEntry("root")==null) CodexDataV2.init();
        System.out.println("NPL_TEST Codex npl_recognition = " + (CodexDataV2.getEntry("npl_recognition")!=null));
        for(String entry : new String[]{"npl_cat_navies", "npl_recognition", "npl_home_navies", "npl_local_commands", "npl_reserves", "npl_yard_report"}) {
            check((CodexDataV2.getEntry(entry)!=null)==npl, "missing/unexpected entry "+entry);
        }
        Map<String,Integer> commands=new TreeMap<>(),equipment=new TreeMap<>();
        String[] markets={"kazeron","madeira","fikenhild","salamanca","laicaille_habitat","mazalot","yesod","mairaath","olinadu"};
        for(String id:markets) {
            MarketAPI market=camp.getEconomy().getMarket(id);
            check(market!=null && "persean".equals(market.getFactionId()), "market "+id);
            for(int i=0;i<12;i++){
                PatrolType type= new PatrolType[]{PatrolType.FAST,PatrolType.COMBAT,PatrolType.HEAVY}[i%3];
                RouteManager.RouteData route=new RouteManager.RouteData("npl-test",market, 6261245L+i*309506785L+id.hashCode(),null);
                route.setTimestamp(camp.getClock().getTimestamp());
                CampaignFleetAPI fleet=MilitaryBase.createPatrol(type,"persean",route,market,null,route.getRandom());
                check(fleet!=null && fleet.getFlagship()!=null, "missing patrol "+id);
                check("persean".equals(fleet.getFaction().getId()),"patrol faction");
                String command=fleet.getMemoryWithoutUpdate().getString("$npl_command");
                if(command==null) federal++; else local++;
                commands.merge(command==null?"federal":command,1,Integer::sum);
                if(i<4||i==8) {
                    fleet.inflateIfNeeded();
                    check(fleet.isInflated(), "uninflated");
                    inflated++;
                }
                int points=0;float cost=0;
                StringJoiner ships=new StringJoiner(",");
                for(FleetMemberAPI m:fleet.getFleetData().getMembersListCopy()){
                    if(m.isCivilian()||m.isFighterWing())continue;
                    String h=m.getHullSpec().getHullId();
                    ships.add(h);
                    points+=m.getFleetPointCost();
                    cost+=m.getUnmodifiedDeploymentPointsCost();
                    equipment.merge((command==null?"federal:":"regional:")+(h.startsWith("pl_")?"PL":h.startsWith("platt_")?"ATT":"stock"),1,Integer::sum);
                }
                fp+=points;dp+=cost;
                System.out.println("NPL_ROW "+id+" "+i+" "+type+" "+command+" "+points+" "+cost+" "+fleet.getNameWithFaction()+" | "+ships);
            }
        }
        System.out.println("NPL_TEST local="+local+" federal="+federal+" fp="+fp+" dp="+dp+" inflated="+inflated+" "+commands+" "+equipment);
        check(federal>0 && (npl ? local>0 : local==0), "unexpected regional share");
        String testedMode=System.getProperty("npl.mode", "");
        if(testedMode.equals("only_pla") || testedMode.equals("only_att")) {
            String suffix=testedMode.equals("only_pla") ? "PL" : "ATT";
            check(!npl && equipment.getOrDefault("federal:"+suffix,0)>0,"missing standalone pack "+suffix);
            check(Global.getSettings().getModManager().isModEnabled("pl_additions")==suffix.equals("PL"),"PLA mismatch");
            check(Global.getSettings().getModManager().isModEnabled("platt")==suffix.equals("ATT"),"ATT mismatch");
        }
        if(npl && Global.getSettings().getModManager().isModEnabled("pl_additions"))
            check(equipment.getOrDefault("regional:PL",0)>0, "No PLA hulls");
        if(npl && Global.getSettings().getModManager().isModEnabled("platt"))
            check(equipment.getOrDefault("regional:ATT",0)>0, "No ATT hulls");
        if (npl) {
            check(commands.size()==10, "missing regional coverage");
            for (String source:new String[]{"kazeron","laicaille_habitat"}) {
                String target=source.equals("kazeron") ? "olinadu" : "mayasura";
                MarketAPI port=camp.getEconomy().getMarket(source);
                int guests=0;
                for(int i=0;i<48;i++) {
                    var r = new RouteManager.RouteData("npl-guest",port, 801L+i*209736631L+source.hashCode(),null);
                    r.setTimestamp(camp.getClock().getTimestamp());
                    CampaignFleetAPI fleet=MilitaryBase.createPatrol(PatrolType.FAST,"persean",r,port,null,r.getRandom());
                    if(target.equals(fleet.getMemoryWithoutUpdate().getString("$npl_command"))) {
                        if (guests==0)fleet.inflateIfNeeded();
                        guests++;
                    }
                }
                System.out.println("NPL_TEST guest "+source+" -> "+target+" = "+guests+"/48");
                check(guests>0,"no guests for "+source);
            }
        }
        if(npl && !"allpacks".equals(System.getProperty("npl.mode"))) {
            java.nio.file.Path root=java.nio.file.Path.of(System.getProperty("npl.saves")).toRealPath();
            java.nio.file.Path slot=root.resolve(camp.getSaveDirName()).toRealPath();
            check(slot.getParent().equals(root) && java.nio.file.Files.isRegularFile(slot.resolve("descriptor.xml")), "missing test slot");
            String reload=CampaignGameManager.o00000(slot.toString(),ui,ui);
            check(reload==null, "campaign reload failed "+reload);
            CampaignEngine loaded=CampaignEngine.getInstance();
            check(loaded!=camp, "no new engine on reload");
            MarketAPI home=loaded.getEconomy().getMarket("fikenhild");
            int active=0;
            for(int i=0;i<12;i++) {
                RouteManager.RouteData r=new RouteManager.RouteData("npl-test",home,6261245L+i*309506785L+"fikenhild".hashCode(),null);
                r.setTimestamp(loaded.getClock().getTimestamp());
                CampaignFleetAPI fresh=MilitaryBase.createPatrol(PatrolType.FAST,"persean",r,home,null,r.getRandom());
                fresh.inflateIfNeeded();
                if ("westernesse".equals(fresh.getMemoryWithoutUpdate().getString("$npl_command")))active++;
            }
            System.out.println("NPL_TEST fresh Westernesse patrols after reload="+active+"/12");
            check(active>0 && active<12,"missing plugin after reload");
        }
    }
    static void check(boolean ok, String error){
        if (!ok) throw new AssertionError(error);
    }
}
