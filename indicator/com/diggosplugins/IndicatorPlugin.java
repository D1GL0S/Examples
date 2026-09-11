
package com.diggosplugins;

import com.google.inject.Inject;
import com.google.inject.Provides;
import com.diggosplugins.EthanApiPlugin.EthanApiPlugin;
import com.diggosplugins.PacketUtils.PacketUtilsPlugin;
import net.runelite.api.Client;
import net.runelite.api.events.GameTick;
import net.runelite.client.config.ConfigManager;
import net.runelite.client.eventbus.Subscribe;
import net.runelite.client.plugins.Plugin;
import net.runelite.client.plugins.PluginDependencies;
import net.runelite.client.plugins.PluginDependency;
import net.runelite.client.plugins.PluginDescriptor;
import net.runelite.client.ui.overlay.Overlay;
import net.runelite.client.ui.overlay.OverlayManager;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@PluginDescriptor(name="<html><font color=\"#FF0000\">[D]</font> Indicator</html>", description="", tags={"Diggos"})
@PluginDependencies(value={@PluginDependency(value=PacketUtilsPlugin.class), @PluginDependency(value=EthanApiPlugin.class)})
public class IndicatorPlugin
extends Plugin {
    private static final Logger log = LoggerFactory.getLogger(IndicatorPlugin.class);
    @Inject
    private Client client;
    @Inject
    private IndicatorConfig config;
    @Inject
    private ConfigManager configManager;
    @Inject
    private OverlayManager overlayManager;
    @Inject
    private IndicatorOverlay indicatorOverlay;
    public int timeout = 0;

    @Provides
    private IndicatorConfig getConfig(ConfigManager configManager) {
        return (IndicatorConfig)configManager.getConfig(IndicatorConfig.class);
    }

    protected void startUp() {
        log.info("Starting up..");
        this.overlayManager.add((Overlay)this.indicatorOverlay);
    }

    protected void shutDown() throws Exception {
        log.info("Shutting down..");
        this.overlayManager.remove((Overlay)this.indicatorOverlay);
    }

    @Subscribe
    public void onGameTick(GameTick event) {
        if (this.timeout > 0) {
            --this.timeout;
            return;
        }
    }
}

