from util.constants import *
from abc import ABC, abstractmethod

class PhoneType(ABC):
    '''Base class to represent a phone type, with extraction and folder structure testing function.'''
    
    def __init__(self):
        self.duplicate_count = 0
        self.encodings = ENCODINGS
        self.null_type_offsets = NULL_TYPE_OFFSETS
        self.plaintext_cutoff_offsets = PLAINTEXT_CUTOFF_OFFSETS
        self.sh_type_offsets = SH_TYPE_OFFSETS
        self.so_type_offsets = SO_TYPE_OFFSETS
        self.so_no_garb_offsets = SO_NO_GARB

    @abstractmethod
    def extract(self, top_folder_directory):
        '''Method to extract given data into a format that an emulator can use.

        :param top_folder_directory: Top folder directory to extract games from.
        '''
        ...

    @staticmethod
    @abstractmethod
    def test_structure(self, top_folder_directory):
        '''Method to test the given folder structure to classify which phone type data is given.
        
        :param top_folder_directory: Top folder directory to extract games from.
        '''
        ...
