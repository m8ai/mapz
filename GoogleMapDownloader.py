#!/usr/bin/python
# GoogleMapDownloader.py 
# Created by Hayden Eskriett [http://eskriett.com]
#
# A script which when given a longitude, latitude and zoom level downloads a
# high resolution google map
# Find the associated blog post at: http://blog.eskriett.com/2013/07/19/downloading-google-maps/

#import urllib3 as urllib
import urllib.request
#import Image
from PIL import Image
import os
import math
import time
import random

class GoogleMapDownloader:
    """
        A class which generates high resolution google maps images given
        a longitude, latitude and zoom level
    """

    def __init__(self, lat, lng, zoom=12):
        """
            GoogleMapDownloader Constructor

            Args:
                lat:    The latitude of the location required
                lng:    The longitude of the location required
                zoom:   The zoom level of the location required, ranges from 0 - 23
                        defaults to 12
        """
        self._lat = lat
        self._lng = lng
        self._zoom = zoom
        self._tilesize = 512

    def getXY(self):
        """
            Generates an X,Y tile coordinate based on the latitude, longitude 
            and zoom level

            Returns:    An X,Y tile coordinate
        """
        
        tile_size = 512 

        # Use a left shift to get the power of 2
        # i.e. a zoom level of 2 will have 2^2 = 4 tiles
        numTiles = 1 << self._zoom

        # Find the x_point given the longitude
        point_x = (tile_size/ 2 + self._lng * tile_size / 360.0) * numTiles // tile_size

        # Convert the latitude to radians and take the sine
        sin_y = math.sin(self._lat * (math.pi / 180.0))

        # Calulate the y coorindate
        point_y = ((tile_size / 2) + 0.5 * math.log((1+sin_y)/(1-sin_y)) * -(tile_size / (2 * math.pi))) * numTiles // tile_size

        return int(point_x), int(point_y)

    def cacheTilesAndCreateImage(self, **kwargs):
        """
            Downloads the tiles into the tile folder
            
            Args:
                start_x:        The top-left x-tile coordinate
                start_y:        The top-left y-tile coordinate
                tile_width:     The number of tiles wide the image should be -
                                defaults to 5
                tile_height:    The number of tiles high the image should be -
                                defaults to 5
            Uses a n * m matrix of 12x8 tile size matrix
        """

        start_x = kwargs.get('start_x', None)
        start_y = kwargs.get('start_y', None)
        tile_width = kwargs.get('tile_width', 5)
        tile_height = kwargs.get('tile_height', 5)
        zoom = kwargs.get('zoom',self._zoom)
        tile_size = self._tilesize

        # Check that we have x and y tile coordinates
        if start_x == None or start_y == None :
            start_x, start_y = self.getXY()

        # Determine the size of the image
        width, height = tile_size * tile_width, tile_size * tile_height
        
        #Create a new image of the size require
        #print('width ' + str(width) + ' height ' + str(height))
        map_img = Image.new('RGB', (width,height))
        
        # create outer matrix containing inner ones
        inner_x, inner_y = 12, 8
        outer_x = tile_width // inner_x;
        outer_y = tile_height // inner_y;
        if tile_width % inner_x > 0:
            outer_x += 1
        if tile_height % inner_y > 0:
            outer_y += 1

        print("outer matrix size is "+str(outer_x) + "x" + str(outer_y))
        outerM = [[bool for i in range(outer_x)] for j in range(outer_y)]
        count = 0

        for x in range(0, outer_x):
            for y in range(0, outer_y) :
                outerM[x][y] = False
                if outerM[x][y] == False :
                    for ix in range(0, inner_x):
                        for iy in range(0, inner_y) :
                            absolute_x = start_x + x * inner_x + ix
                            absolute_y = start_y + y * inner_y + iy
                            # get only if within range
                            if (absolute_x < start_x + tile_width) and (absolute_y < start_y + tile_height) :
                                url = 'https://mt0.google.com/vt?lyrs=p&scale=2&x='+str(absolute_x)+'&y='+str(absolute_y)+'&z='+str(zoom)+'&hl=de'
                                current_tile = 'tile/{0:0>3}-{1:0>3}.jpeg'.format(absolute_x,absolute_y)
                                #print(current_tile)
                                if os.path.isfile(current_tile):
                                    print ("found in cache "  + current_tile)
                                else:
                                    # sleep only once before fetching an ULR, 
                                    # if not done for this inner cluster
                                    if outerM[x][y] == False :
                                        sl = random.randint(300, 600)
                                        print("sleep " + str(sl))
                                        time.sleep(sl)
                                        outerM[x][y] = True
                                    print ("retrieve " + current_tile)
                                    f = open(current_tile, 'wb')
                                    f.write(urllib.request.urlopen(url).read())
                                    f.close()
                                count += 1
                                
                                # add tile to jigsaw
                                im = Image.open(current_tile)
                                # calculate absolute positions starting from zero
                                abs_zero_x = x * inner_x + ix
                                abs_zero_y = y * inner_y + iy
                                map_img.paste(im, (abs_zero_x*tile_size, abs_zero_y*tile_size))
                
                outerM[x][y] = True
        print(count)
        return map_img

def main():
    gmd = GoogleMapDownloader(-42 , 173, 7)
    print("The tile coorindates are {}".format(gmd.getXY()))

    try:
        img = gmd.cacheTilesAndCreateImage(start_x=4,start_y=11,tile_width=124,tile_height=83,zoom=7)
    except IOError:
        print("Cannot progress - IOError possibly due to an invalid image download")
    else:
        #Save the image to disk
        img.save("world_hires.png")
        print("The map has successfully been created")


if __name__ == '__main__':  main()