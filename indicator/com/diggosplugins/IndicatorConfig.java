
package com.diggosplugins;

import java.awt.Color;
import net.runelite.client.config.Config;
import net.runelite.client.config.ConfigGroup;
import net.runelite.client.config.ConfigItem;

@ConfigGroup(value="indicator")
public interface IndicatorConfig
extends Config {
    @ConfigItem(keyName="playerNames", name="Player Names", description="Comma-separated list of player names to highlight")
    default public String playerNames() {
        return "";
    }

    @ConfigItem(keyName="itemNames", name="Item Names", description="Comma-separated list of item names to highlight players wearing them")
    default public String itemNames() {
        return "";
    }

    @ConfigItem(keyName="highlightColor", name="Highlight Color", description="Color to highlight players")
    default public Color highlightColor() {
        return Color.RED;
    }

    @ConfigItem(keyName="minValueForHighlight", name="Minimum value for highlight", description="Players with equipment value >= this amount will be highlighted (0 to disable)")
    default public int minValueForHighlight() {
        return 1000000000;
    }

    @ConfigItem(keyName="useShortPriceFormat", name="Use short price format", description="Display prices in short format (e.g., 1.2B, 3.4M, 5.6K)")
    default public boolean useShortPriceFormat() {
        return true;
    }
}

