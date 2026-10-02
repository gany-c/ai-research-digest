import json
import unittest
from unittest.mock import patch
import main

class Response:
    def __init__(self, payload): self.data=json.dumps(payload).encode()
    def __enter__(self): return self
    def __exit__(self,*args): pass
    def read(self,*args): return self.data

class ProductSelectionTests(unittest.TestCase):
    def article(self,score,title='Product',kind='Company announcement',recency=0):
        return main.Article('Google AI',title,'https://example.com/'+title,'2026-10-02','Source text',False,content_type=kind,popularity_score=score,recency_score=recency)

    def test_top_five_total_preserves_other_sections(self):
        products=[self.article(n,title=str(n)) for n in range(9)]
        paper=self.article(100,title='Paper',kind='Research preprint')
        selected=main.select_product_links(products+[paper])
        self.assertEqual([a.popularity_score for a in selected[:-1]],[8,7,6,5,4])
        self.assertIs(selected[-1],paper)

    def test_recency_tie_and_no_padding(self):
        old,new=self.article(0,'old',recency=1),self.article(0,'new',recency=2)
        self.assertEqual(main.select_product_links([old,new]),[new,old])

    def test_exact_url_popularity_and_reposts(self):
        entries=[{'link':'https://blog.google/a/','title':'A'},{'link':'https://blog.google/b/','title':'B'}]
        hits=[{'url':'https://blog.google/a/?utm_source=hn','points':100},{'url':'https://blog.google/a/','points':40},{'url':'https://blog.google/b/','points':110},{'url':'https://other.example/a/','points':999}]
        with patch.object(main.urllib.request,'urlopen',return_value=Response({'hits':hits})):
            ranked=main.rank_product_candidates('Google AI',entries,1)
        self.assertEqual([e['title'] for e in ranked],['B','A'])
        self.assertEqual(ranked[1]['product_points'],100)

    def test_popularity_outage_is_explicit_fallback(self):
        entry={'link':'https://blog.google/a/','title':'A'}
        with patch.object(main.urllib.request,'urlopen',side_effect=OSError('offline')):
            ranked=main.rank_product_candidates('Google AI',[entry],1)
        self.assertEqual(ranked[0]['product_points'],0)
        self.assertIn('unavailable',ranked[0]['product_reason'])

    def test_meta_dates_stay_with_card(self):
        parser=main.MetaBlogParser()
        parser.feed('<div><section><time>July 27, 2026</time><a href="/blog/first/">First article</a></section><section><a href="/blog/second/">Second article</a><time>July 21, 2026</time></section></div>')
        self.assertEqual(parser.entries['https://ai.meta.com/blog/first']['published'],'2026-07-27')
        self.assertEqual(parser.entries['https://ai.meta.com/blog/second']['published'],'2026-07-21')

    def test_seen_product_links_are_removed_before_ranking(self):
        feed=b'<rss version="2.0"><channel><title>Google</title><item><title>Already seen</title><link>https://blog.google/seen/</link></item></channel></rss>'
        response=Response({});response.data=feed
        with patch.object(main.urllib.request,'urlopen',return_value=response),patch.object(main,'rank_product_candidates') as rank:
            articles,status=main.fetch_feed('Google AI',main.FEEDS['Google AI'],{'https://blog.google/seen'})
        self.assertEqual(articles,[]);rank.assert_not_called()

if __name__=='__main__':unittest.main()
