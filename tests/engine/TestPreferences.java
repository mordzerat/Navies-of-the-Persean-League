package headless;

import java.util.HashMap;
import java.util.Map;
import java.util.Set;
import java.util.HashSet;
import java.util.prefs.AbstractPreferences;
import java.util.prefs.Preferences;
import java.util.prefs.PreferencesFactory;

/**
 * The campaign manager remembers the last save in Java Preferences independently
 * of settings.paths.saves. Use a process-local overlay for ALL preference writes
 * and hide the previous Continue slot. The installed launcher can still read
 * user configuration on existing nodes. Fail closed if unavailable.
 */
public final class TestPreferences implements PreferencesFactory {
    // The JDK determines HKCU vs HKLM via identity comparison with userRoot().
    // Supply native identity only during calls made to the original read methods.
    private static final ThreadLocal<Boolean> reading = new ThreadLocal<>();
    private final Node user;
    private final Node system = new Node(null, "", null);
    public TestPreferences() {
        try {
            var ctor = Class.forName("java.util.prefs.WindowsPreferencesFactory").getDeclaredConstructor();
            ctor.setAccessible(true);
            var nativeFactory = (PreferencesFactory) ctor.newInstance();
            user = new Node(null, "", nativeFactory.userRoot());
        } catch (Exception e) { throw new IllegalStateException("Cannot set up preference overlay",e); }
    }
    @Override public Preferences userRoot() { return reading.get()==Boolean.TRUE ? user.readOnly : user; }
    @Override public Preferences systemRoot() { return system; }

    private static final class Node extends AbstractPreferences {
        final Preferences readOnly;
        final Map<String,String> staged = new HashMap<>();
        final Set<String> children = new HashSet<>();
        Node(Node parent, String name, Preferences readOnly) {
            super(parent,name);
            this.readOnly = readOnly;
        }
        @Override protected String getSpi(String key) {
            if (staged.containsKey(key)) return staged.get(key);
            if (readOnly == null || "continue".equals(key)) return null;
            reading.set(Boolean.TRUE);
            try { return readOnly.get(key,null); } finally { reading.remove(); }
        }
        @Override protected void putSpi(String key, String value) { staged.put(key,value); }
        @Override protected void removeSpi(String key) { staged.put(key,null); }
        @Override protected void removeNodeSpi() { staged.clear(); }
        @Override protected String[] keysSpi() { return staged.keySet().toArray(new String[0]); }
        @Override protected String[] childrenNamesSpi() { return children.toArray(new String[0]); }
        @Override protected AbstractPreferences childSpi(String name) {
            children.add(name);
            Preferences source = null;
            try {
                reading.set(Boolean.TRUE);
                if(readOnly!=null && readOnly.nodeExists(name)) source=readOnly.node(name);
            } catch (java.util.prefs.BackingStoreException e) {throw new IllegalStateException(e);} finally { reading.remove(); }
            return new Node(this,name,source);
        }
        @Override protected void syncSpi() {}
        @Override protected void flushSpi() {}
    }
}
