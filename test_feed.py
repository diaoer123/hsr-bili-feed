import datetime,email.utils,io,json,tempfile, unittest
from unittest.mock import patch
from pathlib import Path
import pathlib
import fetch_feed as feed

class Upstream:
    def __init__(self,status='ok',identity=None): self.status=status; self.identity=identity or {'mid':'1340190821','name':'崩坏星穹铁道','Official':{'role':1,'title':'崩坏：星穹铁道官方账号'}}
    def __call__(self,url,referer=None):
        if 'web-interface/card' in url: return {'code':0,'data':{'card':self.identity}}
        if self.status!='ok': return {'code':-352}
        return {'code':0,'data':{'archives':[{'bvid':'BV1WGUpzVEkW','upMid':1340190821,'title':'官方<em class="keyword">星穹</em>视频','pubdate':1797739200,'state':0},{'bvid':'BV1WGUpzVEkW','upMid':1340190821,'title':'官方<em class="keyword">星穹</em>视频','pubdate':1797739200,'state':0},{'bvid':'BV1XQmmzfEhr','upMid':999,'title':'伪造来源','pubdate':1797739300,'state':0},{'bvid':'BV16EU3z6EZo','upMid':1340190821,'title':'恭喜@测试 中奖','pubdate':1797739400,'state':0}]}}

class FeedTests(unittest.TestCase):
    def test_identity_validation(self):
        with patch.object(feed,'get_json',Upstream()): self.assertEqual(feed.verify_account()['name'],'崩坏星穹铁道')
    def test_wrong_account_and_verification(self):
        bad={'mid':'1340190821','name':'其他','Official':{'role':1}}
        with patch.object(feed,'get_json',Upstream(identity=bad)): self.assertRaises(RuntimeError,feed.verify_account)
        bad['name']='崩坏星穹铁道';bad['Official']['role']=0
        with patch.object(feed,'get_json',Upstream(identity=bad)): self.assertRaises(RuntimeError,feed.verify_account)
    def test_filter_owner_duplicate_and_timestamp(self):
        with patch.object(feed,'get_json',Upstream()):
            items,excluded=feed.fetch_entries(); self.assertEqual([i['id'] for i in items],['bili:BV1WGUpzVEkW']);self.assertEqual(items[0]['author'],'崩坏星穹铁道');self.assertEqual(items[0]['pubDate'],'2026-12-20T04:00:00Z');self.assertEqual(excluded,1)
    def test_api_error_preserves_existing(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            before = {"status": "ok", "items": ["previous"]}
            write = patch.object(feed, "verify_account", Upstream())
            argv = patch.object(feed.sys, "argv", ["fetch_feed.py", "--output", d])
            with write, patch.object(feed, "get_json", Upstream("fail")), patch.object(pathlib.Path, "write_bytes") as writer, patch.object(feed.os, "replace") as replace, patch.object(feed.os, "makedirs") as makedirs, argv:
                with self.assertRaises(SystemExit) as e: feed.main()
                self.assertEqual(e.exception.code, 1); writer.assert_not_called(); replace.assert_not_called()
    def test_rss_roundtrip_and_winner_exclusion(self):
        items=[{'id':'bili:BV1WGUpzVEkW','title':'官方投稿 & 更新','link':feed.LINKS+'BV1WGUpzVEkW','pubDate':'2026-12-20T04:00:00Z','description':'普通描述','_ts':1797739200,'author':'崩坏星穹铁道'}]
        xml=feed.make_rss(items,Upstream().identity,datetime.datetime(2026,12,20,4,50,tzinfo=datetime.timezone.utc));import xml.etree.ElementTree as ET
        rss=ET.fromstring(xml);it=rss.find('channel/item');self.assertEqual(it.findtext('title'),'官方投稿 & 更新');self.assertEqual(it.findtext('link'),items[0]['link']);d=email.utils.parsedate_to_datetime(it.findtext('pubDate'));self.assertEqual(d,datetime.datetime.fromisoformat(items[0]['pubDate'].replace('Z','+00:00')))

if __name__=='__main__': unittest.main()
