package com.diggosplugins;

import com.diggosplugins.NameChangerConfig;
import com.diggosplugins.NameChangerOverlay;
import com.google.inject.Provides;
import java.awt.Color;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Supplier;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import javax.inject.Inject;
import net.runelite.api.Client;
import net.runelite.api.MenuEntry;
import net.runelite.api.Player;
import net.runelite.api.events.ChatMessage;
import net.runelite.api.events.ClientTick;
import net.runelite.api.events.MenuEntryAdded;
import net.runelite.api.events.VarClientStrChanged;
import net.runelite.api.events.WidgetLoaded;
import net.runelite.api.widgets.Widget;
import net.runelite.client.config.ConfigManager;
import net.runelite.client.eventbus.Subscribe;
import net.runelite.client.events.ConfigChanged;
import net.runelite.client.plugins.Plugin;
import net.runelite.client.plugins.PluginDescriptor;
import net.runelite.client.ui.overlay.Overlay;
import net.runelite.client.ui.overlay.OverlayManager;

@PluginDescriptor(name="<html><font color=\"#FF0000\">[D]</font> Name changer</html>", description="Local plug", tags={"names", "nickname", "overlay", "chat", "cosmetic", "highlight", "player", "rsn"})
public class NameChangerPlugin
extends Plugin {
    @Inject
    private Client client;
    @Inject
    private NameChangerConfig config;
    @Inject
    private OverlayManager overlayManager;
    @Inject
    private NameChangerOverlay overlay;
    private final Map<String, String> nameMap = new HashMap<String, String>();
    private final List<ReplacementRule> compiledRules = new ArrayList<ReplacementRule>();
    private boolean loggedFirstHit = false;
    private int scrubErrorCount = 0;
    private static final int SPRITE_FRIENDS_PREVIOUS_USERNAME = 1093;
    private static final Pattern IMG_TAG_PATTERN = Pattern.compile("<img=\\d+>");

    @Provides
    NameChangerConfig provideConfig(ConfigManager configManager) {
        return (NameChangerConfig)configManager.getConfig(NameChangerConfig.class);
    }

    protected void startUp() {
        this.rebuildMap();
        this.overlayManager.add((Overlay)this.overlay);
        System.out.println("[NameChanger] plugin started, " + this.compiledRules.size() + " mapping(s) loaded");
    }

    protected void shutDown() {
        this.overlayManager.remove((Overlay)this.overlay);
        this.nameMap.clear();
        this.compiledRules.clear();
    }

    @Subscribe
    public void onConfigChanged(ConfigChanged event) {
        if (event.getGroup().equals("namechanger")) {
            this.rebuildMap();
        }
    }

    private void rebuildMap() {
        this.nameMap.clear();
        this.compiledRules.clear();
        String raw = this.config.mappings();
        if (raw == null || raw.isBlank()) {
            return;
        }
        for (String line : raw.split("\\r?\\n")) {
            if ((line = line.trim()).isEmpty() || !line.contains("=")) continue;
            String[] parts = line.split("=", 2);
            String real = this.normalize(parts[0]);
            String custom = parts[1].trim();
            if (real.isEmpty() || custom.isEmpty()) continue;
            this.nameMap.put(real, custom);
            Pattern pattern = Pattern.compile("\\b" + Pattern.quote(real) + "\\b", 2);
            this.compiledRules.add(new ReplacementRule(pattern, custom));
        }
    }

    private String normalize(String name) {
        if (name == null) {
            return "";
        }
        return name.replace('\u00a0', ' ').trim().toLowerCase();
    }

    String getCustomName(Player player) {
        if (player == null || player.getName() == null) {
            return null;
        }
        return this.nameMap.get(this.normalize(player.getName()));
    }

    String getCustomNameFor(String realPlayerName) {
        if (realPlayerName == null) {
            return null;
        }
        return this.nameMap.get(this.normalize(realPlayerName));
    }

    @Subscribe
    public void onChatMessage(ChatMessage event) {
        String replaced;
        String message;
        String stripped;
        String custom;
        if (!this.config.replaceInChat() || this.compiledRules.isEmpty()) {
            return;
        }
        String sender = event.getName();
        if (sender != null && !sender.isEmpty() && (custom = this.getCustomNameFor(stripped = sender.replaceAll("<img=\\d+>", "").trim())) != null) {
            event.getMessageNode().setName(sender.replace(stripped, custom));
        }
        if ((message = event.getMessageNode().getValue()) != null && !message.isEmpty() && !(replaced = this.applyRules(message)).equals(message)) {
            event.getMessageNode().setValue(replaced);
        }
    }

    @Subscribe
    public void onMenuEntryAdded(MenuEntryAdded event) {
        this.processMenuEntry(event.getMenuEntry());
    }

    private void processOpenMenu() {
        if (!this.config.replaceInMenu()) {
            return;
        }
        try {
            for (MenuEntry entry : this.client.getMenu().getMenuEntries()) {
                this.processMenuEntry(entry);
            }
        }
        catch (Exception exception) {
            // empty catch block
        }
    }

    private void processMenuEntry(MenuEntry entry) {
        if (!this.config.replaceInMenu()) {
            return;
        }
        String target = entry.getTarget();
        if (target == null || target.isEmpty()) {
            return;
        }
        Player player = entry.getPlayer();
        if (player == null) {
            player = this.findPlayerByName(this.extractPlainName(target));
        }
        if (player != null && player.getName() != null) {
            Color color = this.getIndicatorColor(player);
            String custom = this.getCustomName(player);
            if (color != null || custom != null) {
                String displayName = custom != null ? custom : player.getName();
                Color useColor = color != null ? color : this.config.customNameColor();
                String recolored = this.recolorTarget(target, player.getName(), displayName, useColor);
                if (!recolored.equals(target)) {
                    entry.setTarget(recolored);
                }
                return;
            }
        }
        if (this.compiledRules.isEmpty()) {
            return;
        }
        String replaced = this.applyRules(target);
        if (!replaced.equals(target)) {
            entry.setTarget(replaced);
        }
    }

    private Player findPlayerByName(String name) {
        if (name == null || name.isEmpty()) {
            return null;
        }
        try {
            for (Player p : this.client.getTopLevelWorldView().players()) {
                if (p == null || p.getName() == null || !p.getName().equalsIgnoreCase(name)) continue;
                return p;
            }
        }
        catch (Exception exception) {
            // empty catch block
        }
        return null;
    }

    private String extractPlainName(String target) {
        if (target == null) {
            return null;
        }
        String noTags = target.replaceAll("</?col(=[0-9a-fA-F]{6})?>", "");
        String noLevel = noTags.replaceAll("(?i)\\(level-\\d+\\)", "").trim();
        return noLevel;
    }

    Color getIndicatorColor(Player player) {
        if (player == null) {
            return null;
        }
        if (player == this.client.getLocalPlayer()) {
            return this.config.showOwnName() ? this.config.ownNameColor() : null;
        }
        if (player.isFriend()) {
            return this.config.showFriendNames() ? this.config.friendNameColor() : null;
        }
        if (player.isClanMember()) {
            return this.config.showClanNames() ? this.config.clanNameColor() : null;
        }
        return this.config.showOtherNames() ? this.config.otherNameColor() : null;
    }

    private String recolorTarget(String target, String realName, String displayName, Color color) {
        String hex = String.format("%02x%02x%02x", color.getRed(), color.getGreen(), color.getBlue());
        String colorTag = "<col=" + hex + ">" + displayName + "</col>";
        Pattern taggedName = Pattern.compile("<col=[0-9a-fA-F]{6}>\\s*" + Pattern.quote(realName) + "\\s*</col>", 2);
        Matcher tagged = taggedName.matcher(target);
        if (tagged.find()) {
            return tagged.replaceFirst(Matcher.quoteReplacement(colorTag));
        }
        Pattern plainName = Pattern.compile("\\b" + Pattern.quote(realName) + "\\b", 2);
        Matcher plain = plainName.matcher(target);
        if (plain.find()) {
            return plain.replaceFirst(Matcher.quoteReplacement(colorTag));
        }
        return target;
    }

    @Subscribe
    public void onVarClientStrChanged(VarClientStrChanged event) {
        Widget chatInput;
        if (!this.config.replaceInInterfaces() || this.compiledRules.isEmpty()) {
            return;
        }
        if (event.getIndex() != 359) {
            return;
        }
        String typed = this.client.getVarcStrValue(359);
        if (typed == null || typed.isEmpty()) {
            return;
        }
        String replaced = this.applyRules(typed);
        if (!replaced.equals(typed)) {
            this.client.setVarcStrValue(359, replaced);
        }
        if ((chatInput = this.client.getWidget(162, 57)) != null) {
            this.scrubWidget(chatInput);
        }
    }

    @Subscribe
    public void onWidgetLoaded(WidgetLoaded event) {
        this.scrubInterface();
    }

    @Subscribe
    public void onClientTick(ClientTick event) {
        this.scrubInterface();
        this.processOpenMenu();
    }

    private void scrubInterface() {
        block7: {
            if (!this.config.replaceInInterfaces() || this.compiledRules.isEmpty()) {
                return;
            }
            try {
                Widget[] roots = this.client.getWidgetRoots();
                if (roots == null) {
                    return;
                }
                int widgetsScanned = 0;
                for (Widget root : roots) {
                    widgetsScanned += this.scrubWidget(root);
                }
                Widget chatInput = this.client.getWidget(162, 57);
                if (chatInput != null) {
                    this.scrubWidget(chatInput);
                }
                if (!this.loggedFirstHit) {
                    System.out.println("[NameChanger] first interface scan complete, " + widgetsScanned + " widgets scanned this pass");
                    this.loggedFirstHit = true;
                }
            }
            catch (Exception e) {
                ++this.scrubErrorCount;
                if (this.scrubErrorCount > 3) break block7;
                System.out.println("[NameChanger] ERROR during interface scan: " + e);
                e.printStackTrace();
            }
        }
    }

    private int scrubWidget(Widget widget) {
        if (widget == null) {
            return 0;
        }
        int count = 1;
        String text = widget.getText();
        if (text != null && !text.isEmpty()) {
            String replaced;
            String string = replaced = text.contains("<img=") ? this.applyRulesPreservingIcons(text) : this.applyRules(text);
            if (!replaced.equals(text)) {
                this.hideIconSibling(widget, 1093);
                widget.setText(replaced);
                System.out.println("[NameChanger] replaced text in a widget: \"" + text + "\" -> \"" + replaced + "\"");
            }
        }
        count += this.scrubChildren(this.safeGet(() -> widget.getStaticChildren()));
        count += this.scrubChildren(this.safeGet(() -> widget.getDynamicChildren()));
        return count += this.scrubChildren(this.safeGet(() -> widget.getNestedChildren()));
    }

    private void hideIconSibling(Widget widget, int spriteId) {
        try {
            Widget parent = widget.getParent();
            if (parent == null) {
                return;
            }
            for (Widget sibling : this.combine(this.safeGet(() -> parent.getStaticChildren()), this.safeGet(() -> parent.getDynamicChildren()), this.safeGet(() -> parent.getNestedChildren()))) {
                if (sibling == null || sibling == widget || sibling.getSpriteId() != spriteId) continue;
                sibling.setHidden(true);
            }
        }
        catch (Exception exception) {
            // empty catch block
        }
    }

    private Widget[] combine(Widget[] ... arrays) {
        ArrayList<Widget> all = new ArrayList<Widget>();
        for (Widget[] array : arrays) {
            if (array == null) continue;
            for (Widget w : array) {
                all.add(w);
            }
        }
        return all.toArray(new Widget[0]);
    }

    private String applyRulesPreservingIcons(String text) {
        Matcher imgMatcher = IMG_TAG_PATTERN.matcher(text);
        StringBuilder result = new StringBuilder();
        int lastEnd = 0;
        while (imgMatcher.find()) {
            String before = text.substring(lastEnd, imgMatcher.start());
            result.append(this.applyRules(before));
            result.append(imgMatcher.group());
            lastEnd = imgMatcher.end();
        }
        result.append(this.applyRules(text.substring(lastEnd)));
        return result.toString();
    }

    private Widget[] safeGet(Supplier<Widget[]> accessor) {
        try {
            return accessor.get();
        }
        catch (Exception e) {
            return null;
        }
    }

    private int scrubChildren(Widget[] children) {
        if (children == null) {
            return 0;
        }
        int count = 0;
        for (Widget child : children) {
            count += this.scrubWidget(child);
        }
        return count;
    }

    private String applyRules(String text) {
        String result = text;
        for (ReplacementRule rule : this.compiledRules) {
            Matcher matcher = rule.pattern.matcher(result);
            if (!matcher.find()) continue;
            result = matcher.replaceAll(Matcher.quoteReplacement(rule.replacement));
        }
        return result;
    }

    private static final class ReplacementRule {
        private final Pattern pattern;
        private final String replacement;

        private ReplacementRule(Pattern pattern, String replacement) {
            this.pattern = pattern;
            this.replacement = replacement;
        }
    }
}

