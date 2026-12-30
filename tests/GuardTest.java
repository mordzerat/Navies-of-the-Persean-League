package npl;

import com.fs.starfarer.api.campaign.FactionDoctrineAPI;
import com.fs.starfarer.api.campaign.econ.MarketAPI;
import com.fs.starfarer.api.fleet.FleetMemberAPI;
import com.fs.starfarer.api.impl.campaign.fleets.FleetParamsV3;
import com.fs.starfarer.api.impl.campaign.ids.FleetTypes;
import com.fs.starfarer.api.impl.campaign.ids.Personalities;
import org.json.JSONArray;
import org.json.JSONObject;
import org.lwjgl.util.vector.Vector2f;

import java.io.File;
import java.lang.reflect.Proxy;
import java.nio.file.Files;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;

/** Run without a live campaign. None of these fixtures are included in the mod jar. */
public final class GuardTest {
    static void require(boolean ok, String label) { if (!ok) throw new AssertionError(label); }

    static JSONArray csv(String path) throws Exception {
        List<String> text = Files.readAllLines(new File("data/config/" + path + ".csv").toPath());
        String[] names = text.get(0).split(",");
        JSONArray rows = new JSONArray();
        for (int i = 1; i < text.size(); i++) {
            String[] cells = text.get(i).split(",", -1);
            require(cells.length == names.length, "table width");
            JSONObject row = new JSONObject();
            for (int j = 0; j < names.length; j++) row.put(names[j], cells[j]);
            rows.put(row);
        }
        return rows;
    }

    @SuppressWarnings("unchecked")
    static <T> T stub(Class<T> type, Map<String, Object> methods) {
        return (T) Proxy.newProxyInstance(GuardTest.class.getClassLoader(), new Class<?>[]{ type },
                (object, method, args) -> {
                    String name = method.getName();
                    if (name.startsWith("set")) { methods.put("get" + name.substring(3), args[0]); return null; }
                    if (!methods.containsKey(name)) throw new AssertionError("Unexpected call " + name);
                    return methods.get(name);
                });
    }

    public static void main(String[] args) throws Exception {
        Commands commands = new Commands(csv("npl_commands"), csv("npl_rosters"));
        require(commands.all.size() == 9 && commands.byMarket.size() == 12, "market coverage");
        Map<String, Object> owner = new HashMap<>();
        owner.put("getFactionId", "persean");
        MarketAPI market = stub(MarketAPI.class, owner);
        Map<String, Object> doctrine = new HashMap<>(), copy = new HashMap<>();
        FactionDoctrineAPI parent = stub(FactionDoctrineAPI.class, doctrine);
        doctrine.put("clone", stub(FactionDoctrineAPI.class, copy));
        PatrolFactory factory = new PatrolFactory(commands);
        FleetParamsV3 p = new FleetParamsV3((Vector2f) null, "persean", null,
                FleetTypes.PATROL_SMALL, 20, 0, 0, 0, 0, 0, 0);
        p.random = new Random(59903);
        p.timestamp = 0L;
        p.source = market;
        for (String port : commands.byMarket.keySet()) {
            owner.put("getId", port);
            Commands.Command c = commands.byMarket.get(port);
            require(factory.eligible(p) == c, "missing port " + port);
            require(c.weight("third_party") == 0 && c.weight("pl_alcazar") == 0, "federal protection");
            FactionDoctrineAPI derived = c.doctrine(parent);
            require(derived.getWarships() + derived.getCarriers() == 6 && derived.getPhaseShips() == 0, "composition");
            require(copy.size() == 5 && doctrine.size() == 1, "mutated parent or changed quality/quantity");
        }
        owner.put("getId", "jangala"); require(factory.getHandlingPriority(p) < 0, "foreign world");
        owner.put("getId", "mairaath"); owner.put("getFactionId", "mayasura");
        require(factory.eligible(p) == null, "independent Mayasura");
        owner.put("getFactionId", "persean");
        p.factionId = "pirates"; require(factory.eligible(p) == null, "foreign fleet");
        p.factionId = "persean";
        p.doctrineOverride = parent; require(factory.eligible(p) == null, "scripted doctrine"); p.doctrineOverride = null;
        p.flagshipVariantId = "custom"; require(factory.eligible(p) == null, "fixed flagship"); p.flagshipVariantId = null;
        p.averageSMods = 1; require(factory.eligible(p) == null, "custom smods"); p.averageSMods = null;
        p.withOfficers = false; require(factory.eligible(p) == null, "officerless"); p.withOfficers = true;
        p.timestamp = null; require(factory.eligible(p) == null, "missing date"); p.timestamp = 1L;
        p.random = null; require(factory.eligible(p) == null, "unseeded"); p.random = new Random(55677);
        for (String type : new String[]{"trade", "tradeSmuggler", "taskForce", "leagueArmada", "supplyFleet", null}) {
            p.fleetType = type;
            require(factory.eligible(p) == null, "protected fleet " + type);
        }
        String[] names = {FleetTypes.PATROL_SMALL, FleetTypes.PATROL_MEDIUM, FleetTypes.PATROL_LARGE};
        int[] low = {15,30,50}, high = {25,45,75};
        for (int i = 0; i < 3; i++) for (int fp = 0; fp < 110; fp++) {
            p.fleetType = names[i];
            p.combatPts = fp;
            require((factory.eligible(p) != null) == (fp % 5 == 0 && fp >= low[i] && fp <= high[i]), "patrol gate");
        }
        for (int fp = 1; fp <= 300; fp++) {
            Outfitter.Budget b = new Outfitter.Budget(fp, 1.5f * fp);
            require(!b.fits(1,0) && b.fits(0,0), "no extra FP");
            b.fpDelta = -b.fpSlack;
            b.dpDelta = b.dpSlack;
            require(!b.fits(-1,0) && !b.fits(0,1) && b.fits(b.fpSlack, -b.dpSlack), "aggregate drift");
        }
        Map<String,Object> civilian = new HashMap<>();
        civilian.put("isFighterWing", false); civilian.put("isStation", false); civilian.put("isCivilian", true);
        require(Outfitter.role(stub(FleetMemberAPI.class, civilian), false) == null, "keep logistics");
        require(Personalities.AGGRESSIVE.equals(PatrolFactory.personality(3, p.random)), "aggressive captains");
        System.out.println("PASS 12 market assignments, doctrine copies, protected fleets, stock patrol sizes, 300 budget cases");
    }
}
