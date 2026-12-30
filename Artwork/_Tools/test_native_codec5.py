import random
import unittest
import zlib
from native_codec5 import decode, encode, MAX_BLOCK_TOKENS

def balanced(n):
    width=(n-1).bit_length()
    short=(1<<width)-n
    return [width-1]*short+[width]*(n-short)

BOOK=balanced(285)+balanced(30)

class NativeCodec5Tests(unittest.TestCase):
    def test_roundtrip(self):
        for data in (b"", b"abc", b"abc"*4096, bytes(range(256))*1024):
            payload=encode(data,BOOK)
            result=decode(payload,len(data),block_limit=MAX_BLOCK_TOKENS)
            self.assertEqual(result.data,data)
            self.assertEqual(result.checksum,zlib.adler32(data)&0xffffffff)
    def test_multiple_blocks(self):
        data=random.Random(27).randbytes(65000)
        packed=encode(data,BOOK)
        result=decode(packed,len(data),block_limit=MAX_BLOCK_TOKENS)
        self.assertGreater(len(result.block_tokens),1)
        self.assertTrue(all(n==MAX_BLOCK_TOKENS for n in result.block_tokens[:-1]))
        self.assertEqual(result.data,data)
    def test_missing_checksum(self):
        data=b"test"*500
        packed=encode(data,BOOK)
        with self.assertRaises(ValueError):decode(packed[:-4],len(data))
    def test_incorrect_checksum(self):
        data=b"test"*500
        packed=bytearray(encode(data,BOOK))
        bit=decode(packed,len(data)).checksum_bit_offset
        packed[bit//8]^=1<<(7-bit%8)
        with self.assertRaises(ValueError):decode(packed,len(data))
    def test_extra_bytes(self):
        data=b"test"
        packed=encode(data,BOOK)
        with self.assertRaises(ValueError):decode(packed+b"\0",len(data))
    def test_size_bound(self):
        data=b"test"
        packed=encode(data,BOOK)
        with self.assertRaises(ValueError):decode(packed,len(data)-1)
        with self.assertRaises(ValueError):decode(packed,len(data),max_size=3)

if __name__=="__main__":
    unittest.main()
