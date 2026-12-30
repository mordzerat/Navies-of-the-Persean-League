package npl;

import com.fs.starfarer.api.BaseModPlugin;
import com.fs.starfarer.api.Global;
import com.fs.starfarer.api.campaign.GenericPluginManagerAPI;
import com.fs.starfarer.api.impl.codex.CodexDataV2;
import com.fs.starfarer.api.impl.codex.CodexTextEntryLoader;

/** Only transient generic plugins. No new factions, industries or serialized listeners. */
public final class NaviesPlugin extends BaseModPlugin {
    private Commands commands;

    @Override public void onApplicationLoad() throws Exception {
        commands = Commands.load(Global.getSettings());
        Global.getLogger(NaviesPlugin.class).info("NPL loaded " + commands.all.size()
                + " commands for " + commands.byMarket.size() + " League ports.");
    }

    @Override public void onGameLoad(boolean newGame) {
        GenericPluginManagerAPI manager = Global.getSector().getGenericPlugins();
        if (manager.hasPlugin(PatrolFactory.class)) return;
        PatrolFactory factory = new PatrolFactory(commands);
        manager.addPlugin(factory, true);
        manager.addPlugin(factory.commissioning, true);
    }

    @Override public void onAboutToLinkCodexEntries() {
        // 0.98.5 disables the vanilla manual loader. Register only our own subtree,
        // leaving other mods' categories and pending links alone.
        if (CodexDataV2.getEntry("npl_cat_navies") != null) return;
        String file = "data/codex/npl_recognition.txt";
        try {
            CodexTextEntryLoader.parseContents(Global.getSettings().loadText(file, Commands.MOD), file);
            CodexDataV2.rebuildIdToEntryMap(CodexDataV2.getEntry("npl_cat_navies"));
            for (String id : new String[]{"npl_home_navies", "npl_local_commands", "npl_reserves", "npl_yard_report"}) {
                CodexDataV2.makeRelated(CodexDataV2.getEntry("npl_recognition"), CodexDataV2.getEntry(id));
            }
        } catch (Exception ex) {
            Global.getLogger(NaviesPlugin.class).error("NPL could not load the recognition guide", ex);
        }
    }
}
