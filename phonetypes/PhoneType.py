from util.constants import *
from abc import ABC, abstractmethod

class PhoneType(ABC):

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
        ...

    @staticmethod
    @abstractmethod
    def test_structure(self, top_folder_directory):
        ...
