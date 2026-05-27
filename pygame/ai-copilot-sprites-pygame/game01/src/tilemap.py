import pytmx
import pygame

class TileMap:
    def __init__(self, filename):
        self.tmx_data = pytmx.load_pygame(filename)
        self.tiles = []
        for layer in self.tmx_data.visible_layers:
            if isinstance(layer, pytmx.TiledTileLayer):
                for x, y, gid in layer:
                    tile = self.tmx_data.get_tile_image_by_gid(gid)
                    if tile:
                        self.tiles.append((tile, (x * self.tmx_data.tilewidth, y * self.tmx_data.tileheight)))

    def draw(self, surface):
        for tile, pos in self.tiles:
            surface.blit(tile, pos)