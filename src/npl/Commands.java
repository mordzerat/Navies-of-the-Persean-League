package npl;

import com.fs.starfarer.api.SettingsAPI;
import com.fs.starfarer.api.campaign.FactionDoctrineAPI;
import com.fs.starfarer.api.impl.campaign.ids.FleetTypes;
import org.json.JSONArray;
import org.json.JSONObject;

import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.Map;

/** A campaign-independent table. All IDs are text, even when the source pack isn't installed. */
final class Commands {
    static final String ROOT = "data/config/";
    static final String MOD = "npl_navies";
    final Map<String, Command> byMarket = new HashMap<String, Command>();
    final Map<String, Command> all = new LinkedHashMap<String, Command>();

    static final class Command {
        final String id, name, light, medium, heavy;
        final int warships, carriers, size, aggression, share;
        final Map<String, Float> weights = new HashMap<String, Float>();

        Command(JSONObject row) throws Exception {
            id = row.getString("id");
            name = row.getString("name");
            light = row.getString("light");
            medium = row.getString("medium");
            heavy = row.getString("heavy");
            warships = row.getInt("warships");
            carriers = row.getInt("carriers");
            size = row.getInt("size");
            aggression = row.getInt("aggression");
            share = row.getInt("share");
            if (warships + carriers != 6 || warships < 1 || warships > 5 ||
                    size < 1 || size > 5 || aggression < 1 || aggression > 5 ||
                    share < 0 || share > 100) throw new IllegalArgumentException("Bad doctrine for " + id);
        }

        String patrolName(String type) {
            if (FleetTypes.PATROL_SMALL.equals(type)) return light;
            if (FleetTypes.PATROL_MEDIUM.equals(type)) return medium;
            if (FleetTypes.PATROL_LARGE.equals(type)) return heavy;
            return null;
        }

        FactionDoctrineAPI doctrine(FactionDoctrineAPI parent) {
            FactionDoctrineAPI copy = parent.clone();
            copy.setWarships(warships);
            copy.setCarriers(carriers);
            copy.setPhaseShips(0);
            copy.setShipSize(size);
            copy.setAggression(aggression);
            return copy;
        }

        float weight(String hull) {
            Float value = weights.get(hull);
            return value == null ? 0f : value.floatValue();
        }
    }

    static Commands load(SettingsAPI settings) throws Exception {
        return new Commands(settings.loadCSV(ROOT + "npl_commands.csv", MOD),
                settings.loadCSV(ROOT + "npl_rosters.csv", MOD));
    }

    Commands(JSONArray navies, JSONArray roster) throws Exception {
        for (int i = 0; i < navies.length(); i++) {
            JSONObject row = navies.getJSONObject(i);
            Command command = new Command(row);
            if (all.put(command.id, command) != null) throw new IllegalArgumentException(command.id);
            for (String market : row.getString("markets").split("[|]")) {
                if (byMarket.put(market, command) != null) throw new IllegalArgumentException(market);
            }
        }
        for (int i = 0; i < roster.length(); i++) {
            JSONObject row = roster.getJSONObject(i);
            String hull = row.getString("hull");
            for (Command command : all.values()) {
                float value = (float) row.getDouble(command.id);
                if (!(value >= 0 && value <= 4) || command.weights.put(hull, value) != null)
                    throw new IllegalArgumentException("Invalid or repeated preference for " + hull);
            }
        }
    }
}
