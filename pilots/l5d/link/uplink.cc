// Synthetic full-duplex point-to-point bottleneck. No external sockets.
#include "ns3/core-module.h"
#include "ns3/network-module.h"
#include "ns3/internet-module.h"
#include "ns3/point-to-point-module.h"
#include <array>
#include <fstream>
#include <iomanip>
#include <stdexcept>

using namespace ns3;
constexpr unsigned sites = 16, chunks = 64, payload = 1024, answer = 512;
constexpr uint16_t port = 9000, client_port = 20000;
constexpr int64_t epoch = 1'000'000'000;
std::array<Ptr<Socket>,sites> senders;
std::array<int64_t,sites> complete{}, latency{};
unsigned arrivals = 0, replies = 0;
Ipv4Address desk;
std::ofstream trace;

void check(bool yes,const char *msg){
    if (!yes) throw std::runtime_error(msg);
}
int64_t elapsed(){
    return Simulator::Now().GetNanoSeconds()-epoch;
}
void burst(){
    std::array<uint8_t,payload> data{};
    for (unsigned i=0;i<sites;i++){
        for (unsigned j=0;j<chunks;j++){
            data[0]=i; data[1]=j;
            auto p=Create<Packet>(data.data(),payload);
            check(senders[i]->SendTo(p,0,InetSocketAddress(desk,port))==int(payload),"uplink send failed");
        }
    }
}
void receive(Ptr<Socket> server){
    Address from;
    while (auto p=server->RecvFrom(from)){
        const auto t=elapsed();
        uint8_t tag[2];
        check(p->GetSize()==payload && p->CopyData(tag,2)==2,"wrong payload size");
        const unsigned i=tag[0], j=tag[1];
        check(i<sites && i==arrivals/chunks && j==arrivals%chunks,"lost or reordered packet");
        check(InetSocketAddress::ConvertFrom(from).GetPort()==client_port+i,"bad source");
        trace << "up," << i << ',' << j << ',' << p->GetSize() << ",0," << t << '\n';
        ++arrivals;
        if (j+1==chunks){
            complete[i]=t;
            std::array<uint8_t,answer> data{};
            data[0]=i;
            auto q=Create<Packet>(data.data(),answer);
            check(server->SendTo(q,0,from)==int(answer),"downlink send failed");
        }
    }
}
void response(Ptr<Socket> sock){
    while (auto p=sock->Recv()){
        const auto t=elapsed();
        uint8_t i;
        check(p->GetSize()==answer && p->CopyData(&i,1)==1,"wrong reply size");
        check(i<sites && senders[i]==sock && replies==i && complete[i]>0,"bad reply");
        latency[i]=t-complete[i];
        trace << "down," << unsigned(i) << ",0," << p->GetSize() << ',' << complete[i] << ',' << t << '\n';
        ++replies;
    }
}
int main(){
    RngSeedManager::SetSeed(51041);
    RngSeedManager::SetRun(1);
    trace.open("packets.csv");
    trace << "direction,position,sequence,payload_bytes,sent_ns,received_ns\n";
    NodeContainer nodes; nodes.Create(2);
    PointToPointHelper link;
    link.SetDeviceAttribute("DataRate", StringValue("2Mbps"));
    link.SetChannelAttribute("Delay", StringValue("100ms"));
    link.SetQueue("ns3::DropTailQueue","MaxSize",StringValue("2048p"));
    auto devices=link.Install(nodes);
    InternetStackHelper stack; stack.Install(nodes);
    Ipv4AddressHelper ip; ip.SetBase("192.0.2.0","255.255.255.0");
    auto address=ip.Assign(devices);
    desk=address.GetAddress(1);
    auto server=Socket::CreateSocket(nodes.Get(1),UdpSocketFactory::GetTypeId());
    check(server->Bind(InetSocketAddress(desk,port))==0,"server bind");
    server->SetRecvCallback(MakeCallback(&receive));
    for(unsigned i=0;i<sites;i++){
        auto sock=Socket::CreateSocket(nodes.Get(0),UdpSocketFactory::GetTypeId());
        check(sock->Bind(InetSocketAddress(address.GetAddress(0),client_port+i))==0,"client bind");
        senders[i]=sock;
        sock->SetRecvCallback(MakeCallback(&response));
    }
    Simulator::Schedule(NanoSeconds(epoch),&burst);
    Simulator::Stop(Seconds(10));
    Simulator::Run();
    check(arrivals==sites*chunks && replies==sites,"incomplete delivery");
    std::ofstream out("uplink.csv");
    out << "position,up_s,down_s\n" << std::fixed << std::setprecision(9);
    for(unsigned i=0;i<sites;i++)
        out << i << ',' << complete[i]/1e9 << ',' << latency[i]/1e9 << '\n';
    trace.close(); out.close();
    check(trace.good() && out.good(),"write failed");
    std::cout << arrivals << " datagrams delivered, " << replies << " responses" << std::endl;
    Simulator::Destroy();
}
