
package com.diggosplugins;

import java.awt.Color;
import net.runelite.client.config.Config;
import net.runelite.client.config.ConfigGroup;
import net.runelite.client.config.ConfigItem;
import net.runelite.client.config.ConfigSection;

@ConfigGroup(value="namechanger")
public interface NameChangerConfig
extends Config {
    public static final String GROUP = "namechanger";
    @ConfigSection(name="Name mappings", description="Custom name replacement list", position=0)
    public static final String mappingSection = "mappingSection";
    @ConfigSection(name="Name display (Player Indicators style)", description="Which names to show over players and what color to use", position=1)
    public static final String displaySection = "displaySection";
    @ConfigSection(name="Extra", description="Chat, menu, chat input", position=2)
    public static final String extraSection = "extraSection";

    @ConfigItem(keyName="mappings", name="Name mappings", description="One pair per line, format: RealName = CustomName. You can also add your own name.", section="mappingSection", position=0)
    default public String mappings() {
        return "labai = MyFriend";
    }

    @ConfigItem(keyName="showOwnName", name="Show own name", description="Draw a label over your own character", section="displaySection", position=0)
    default public boolean showOwnName() {
        return false;
    }

    @ConfigItem(keyName="ownNameColor", name="Own name color", description="Color of the label over your own character", section="displaySection", position=1)
    default public Color ownNameColor() {
        return Color.CYAN;
    }

    @ConfigItem(keyName="showFriendNames", name="Show friends", description="Draw a label over players on your friends list", section="displaySection", position=2)
    default public boolean showFriendNames() {
        return true;
    }

    @ConfigItem(keyName="friendNameColor", name="Friend color", description="Color of the label over friends", section="displaySection", position=3)
    default public Color friendNameColor() {
        return Color.GREEN;
    }

    @ConfigItem(keyName="showClanNames", name="Show clan", description="Draw a label over players in your clan chat", section="displaySection", position=4)
    default public boolean showClanNames() {
        return true;
    }

    @ConfigItem(keyName="clanNameColor", name="Clan color", description="Color of the label over clan members", section="displaySection", position=5)
    default public Color clanNameColor() {
        return Color.ORANGE;
    }

    @ConfigItem(keyName="showOtherNames", name="Show others", description="Draw a label over all other players", section="displaySection", position=6)
    default public boolean showOtherNames() {
        return false;
    }

    @ConfigItem(keyName="otherNameColor", name="Other color", description="Color of the label over other players", section="displaySection", position=7)
    default public Color otherNameColor() {
        return Color.WHITE;
    }

    @ConfigItem(keyName="customNameColor", name="Mapped name color", description="Players with a custom name mapping are always labeled with this color, regardless of category", section="displaySection", position=8)
    default public Color customNameColor() {
        return Color.YELLOW;
    }

    @ConfigItem(keyName="highlightOutline", name="Player outline", description="Draw a colored outline around the player (same color as their label)", section="displaySection", position=9)
    default public boolean highlightOutline() {
        return true;
    }

    @ConfigItem(keyName="replaceInChat", name="Replace in chat", description="Replace the sender's name in public/clan/private chat", section="extraSection", position=0)
    default public boolean replaceInChat() {
        return true;
    }

    @ConfigItem(keyName="replaceInMenu", name="Replace in menu (right-click)", description="Replace the name in the right-click context menu", section="extraSection", position=1)
    default public boolean replaceInMenu() {
        return true;
    }

    @ConfigItem(keyName="replaceInInterfaces", name="Replace in interfaces", description="Replace names shown anywhere in the interface: trade window, duel screen, friends/clan list, and the chat input box while typing", section="extraSection", position=2)
    default public boolean replaceInInterfaces() {
        return true;
    }
}

